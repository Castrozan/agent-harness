import os
import re
from datetime import datetime
from pathlib import Path

from twikit_cli_authentication import get_client
from twikit_cli_serializers import output_json, serialize_tweet

INBOX_DIRECTORY_VARIABLE = "TWIKIT_READING_INBOX_DIRECTORY"
DEFAULT_INBOX_DIRECTORY = "~/vault/ReadItLater Inbox"
LEDGER_PATH_VARIABLE = "TWIKIT_READING_INBOX_LEDGER"
DEFAULT_LEDGER_PATH = "~/.local/state/twikit/bookmarks-sent-to-inbox.txt"


def current_local_time():
    return datetime.now()


def resolve_inbox_directory(requested_directory):
    directory = (
        requested_directory
        or os.environ.get(INBOX_DIRECTORY_VARIABLE)
        or DEFAULT_INBOX_DIRECTORY
    )
    return Path(directory).expanduser()


def resolve_ledger_path():
    return Path(
        os.environ.get(LEDGER_PATH_VARIABLE) or DEFAULT_LEDGER_PATH
    ).expanduser()


def read_ledger(ledger_path):
    if not ledger_path.is_file():
        return set()
    return set(ledger_path.read_text(encoding="utf-8").split())


def append_to_ledger(ledger_path, tweet_identifiers):
    if not tweet_identifiers:
        return
    ledger_path.parent.mkdir(parents=True, exist_ok=True)
    with ledger_path.open("a", encoding="utf-8") as ledger:
        ledger.writelines(f"{identifier}\n" for identifier in tweet_identifiers)


def render_inbox_note(serialized_tweet):
    author = serialized_tweet["user"]
    status_url = serialized_tweet["url"]
    quoted_lines = [
        f"> {line}" for line in (serialized_tweet["text"].splitlines() or [""])
    ]
    return "\n".join(
        [
            "[[ReadItLater]] [[Tweet]]",
            "",
            f"# [{author['name']}]({status_url})",
            "",
            *quoted_lines,
            "> ",
            f"> — {author['name']} (@{author['username']}) [{serialized_tweet['created_at']}]({status_url})",
            "",
        ]
    )


def build_note_file_name(author_name, written_at, directory):
    safe_author_name = author_name.replace("/", " ").replace("\n", " ")
    base_name = f"Tweet from {safe_author_name} ({written_at:%Y-%m-%d %H-%M-%S})"
    candidate = f"{base_name}.md"
    suffix = 2
    while (directory / candidate).exists():
        candidate = f"{base_name} {suffix}.md"
        suffix += 1
    return candidate


def status_pattern(tweet_id):
    return re.compile(rf"/status/{re.escape(str(tweet_id))}(?!\d)")


def is_already_captured(bookmark, already_sent, known_notes):
    if str(bookmark.id) in already_sent:
        return True
    pattern = status_pattern(bookmark.id)
    return any(pattern.search(note) for note in known_notes)


def write_new_bookmarks(bookmarks, directory, ledger_path):
    known_notes = [note.read_text(encoding="utf-8") for note in directory.glob("*.md")]
    already_sent = read_ledger(ledger_path)
    written = []
    newly_sent = []
    for bookmark in bookmarks:
        if is_already_captured(bookmark, already_sent | set(newly_sent), known_notes):
            continue
        serialized_tweet = serialize_tweet(bookmark)
        file_name = build_note_file_name(
            serialized_tweet["user"]["name"], current_local_time(), directory
        )
        (directory / file_name).write_text(
            render_inbox_note(serialized_tweet), encoding="utf-8"
        )
        written.append(file_name)
        newly_sent.append(str(bookmark.id))
    append_to_ledger(ledger_path, newly_sent)
    return written


async def command_bookmarks_to_inbox(args):
    directory = resolve_inbox_directory(args.inbox)
    if not directory.is_dir():
        output_json(
            {
                "error": f"Inbox directory does not exist: {directory}",
                "inbox": str(directory),
            }
        )
        return
    client = await get_client()
    try:
        bookmarks = list(await client.get_bookmarks(count=args.limit))
        written = write_new_bookmarks(bookmarks, directory, resolve_ledger_path())
        output_json(
            {
                "written": written,
                "skipped": len(bookmarks) - len(written),
                "inbox": str(directory),
            }
        )
    except Exception as error:
        output_json(
            {
                "error": f"Failed to copy bookmarks to inbox: {error}",
                "inbox": str(directory),
            }
        )


def register_subcommands(subparsers):
    bookmarks_to_inbox_parser = subparsers.add_parser(
        "bookmarks-to-inbox", help="Write new bookmarks into the reading inbox"
    )
    bookmarks_to_inbox_parser.add_argument("-n", "--limit", type=int, default=20)
    bookmarks_to_inbox_parser.add_argument(
        "--inbox", help="Inbox directory (default from TWIKIT_READING_INBOX_DIRECTORY)"
    )


COMMAND_HANDLERS = {
    "bookmarks-to-inbox": command_bookmarks_to_inbox,
}
