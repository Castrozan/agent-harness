import argparse
import json
import sys
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from grok_search import GrokSearchError, ask_grok

DEFAULT_DIGEST_DIRECTORY = "~/vault/ReadItLater Inbox"
DIGEST_REQUEST = (
    "Search X for the last 24 hours on: {topic}. Report the most discussed and the most "
    "insightful posts, what practitioners disagree about, and anything new worth acting on. "
    "For each item give the post URL, the author handle, the date and a one-line gist."
)


@dataclass(frozen=True)
class DigestRun:
    directory: Path
    deep: bool
    timeout_seconds: int
    written_on: date


def digest_file_name(topic, written_on):
    safe_topic = topic.replace("/", " ").replace("\n", " ")
    return f"X digest {safe_topic} ({written_on.isoformat()}).md"


def render_digest_note(topic, answer, written_on):
    lines = [
        "[[ReadItLater]] [[X Digest]]",
        "",
        f"# X digest: {topic} ({written_on.isoformat()})",
        "",
        answer["message"].strip(),
    ]
    if answer["xposts"]:
        lines += ["", "## Posts cited", ""]
        lines += [f"- {post['url']}" for post in answer["xposts"]]
    return "\n".join(lines) + "\n"


def write_digests(topics, run, ask=ask_grok):
    written = []
    skipped = []
    failed = []
    for topic in topics:
        note_path = run.directory / digest_file_name(topic, run.written_on)
        if note_path.exists():
            skipped.append(note_path.name)
            continue
        try:
            answer = ask(
                DIGEST_REQUEST.format(topic=topic),
                "expert",
                run.deep,
                run.timeout_seconds,
            )
        except GrokSearchError as error:
            failed.append({"topic": topic, "error": str(error)})
            continue
        note_path.write_text(
            render_digest_note(topic, answer, run.written_on), encoding="utf-8"
        )
        written.append(note_path.name)
    return {
        "written": written,
        "skipped": skipped,
        "failed": failed,
        "directory": str(run.directory),
    }


def parse_command_line(arguments):
    parser = argparse.ArgumentParser(
        prog="x-digest",
        description="Ask Grok for a one-day X digest per topic and write each as a note.",
    )
    parser.add_argument("--topic", action="append", required=True, dest="topics")
    parser.add_argument("--directory", default=DEFAULT_DIGEST_DIRECTORY)
    parser.add_argument("--deep", action="store_true")
    parser.add_argument("--timeout", type=int, default=600, metavar="SECONDS")
    return parser.parse_args(arguments)


def main(arguments=None):
    options = parse_command_line(arguments)
    directory = Path(options.directory).expanduser()
    if not directory.is_dir():
        print(
            json.dumps(
                {
                    "error": f"Digest directory does not exist: {directory}",
                    "directory": str(directory),
                }
            )
        )
        return 1
    report = write_digests(
        options.topics,
        DigestRun(directory, options.deep, options.timeout, date.today()),
    )
    print(json.dumps(report, ensure_ascii=False))
    return 1 if report["failed"] else 0


if __name__ == "__main__":
    sys.exit(main())
