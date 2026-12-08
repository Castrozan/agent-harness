import argparse
import contextlib
import fcntl
import json
import os
import re
import subprocess
import sys
from pathlib import Path

from index_configuration import index_configuration
from index_freshness import fingerprint
from query_document import InvalidQuery, query_document

PROGRAM = "knowledge-search"
DEFAULT_RESULTS = 5
REFRESH_TIMEOUT_SECONDS = 900
SEARCH_TIMEOUT_SECONDS = 60
ERROR_CHARACTERS = 300
ERROR_LINE = re.compile(r"\w*error: ", re.IGNORECASE)
INVALID_QUERY_EXIT = 2
SEARCH_FAILED_EXIT = 1
DESCRIPTION = """\
Search this machine's knowledge files by keywords and meaning at once.

Write the searches yourself, one typed line per argument:
  lex:    words the text would contain; "quoted phrase" is exact, -word excludes
  vec:    the question in plain language
  hyde:   a sentence the answer itself would plausibly contain
  intent: what you are trying to achieve; optional and never searched alone

Give two or three lines worded differently. Results are ranked by fused keyword
and vector rank and are not reranked: judge relevance yourself and read the file
before relying on a snippet. An edited file is indexed again before the search.
"""
EXAMPLE = (
    f"example:\n  {PROGRAM} 'lex: rebuild sudoers' "
    "'vec: why does rebuild never ask for a password'"
)


class SearchFailed(Exception):
    pass


def failure_message(standard_error):
    stated = [line for line in standard_error.splitlines() if ERROR_LINE.match(line)]
    return (stated[-1] if stated else standard_error.strip())[-ERROR_CHARACTERS:]


def state_directory():
    cache_home = os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache"
    return Path(cache_home) / "qmd"


def acquire_search_slot(directory, index_name, slot_count):
    slot_paths = [
        directory / f"{index_name}.slot-{number}.lock" for number in range(slot_count)
    ]
    for slot_path in slot_paths:
        slot = open(slot_path, "w")
        try:
            fcntl.flock(slot, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return slot
        except BlockingIOError:
            slot.close()
    slot = open(slot_paths[os.getpid() % slot_count], "w")
    fcntl.flock(slot, fcntl.LOCK_EX)
    return slot


@contextlib.contextmanager
def exclusive_lock(path):
    with open(path, "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        yield


def replace_atomically(path, text):
    replacement = path.with_name(f"{path.name}.{os.getpid()}")
    replacement.write_text(text)
    replacement.replace(path)


class KnowledgeIndex:
    def __init__(self, settings, directory):
        self.settings = settings
        self.name = settings["indexName"]
        self.directory = directory
        self.configuration = json.dumps(index_configuration(settings), sort_keys=True)
        self.configuration_file = directory / f"{self.name}.yml"
        self.database = directory / f"{self.name}.sqlite"
        self.indexed_state_record = directory / f"{self.name}.indexed-state"
        self.refresh_lock = directory / f"{self.name}.refresh.lock"

    def run(self, arguments, timeout, standard_output=None):
        command = [self.settings["qmdExecutable"], "--index", self.name, *arguments]
        try:
            completed = subprocess.run(
                command,
                stdout=standard_output,
                stderr=subprocess.PIPE,
                text=True,
                timeout=timeout,
                env={**os.environ, "QMD_CONFIG_DIR": str(self.directory)},
            )
        except subprocess.TimeoutExpired as expired:
            raise SearchFailed(
                f"qmd {arguments[0]} ran past {timeout} seconds and was stopped"
            ) from expired
        if completed.returncode != 0:
            raise SearchFailed(failure_message(completed.stderr))

    def records(self, current_state):
        return (
            self.database.exists()
            and self.indexed_state_record.exists()
            and self.indexed_state_record.read_text() == current_state
        )

    def refresh_when_stale(self):
        current_state = (
            f"{fingerprint(self.settings['collections'])}\n{self.configuration}"
        )
        if self.records(current_state):
            return
        with exclusive_lock(self.refresh_lock):
            if self.records(current_state):
                return
            replace_atomically(self.configuration_file, self.configuration)
            for step in ("update", "embed"):
                self.run([step], REFRESH_TIMEOUT_SECONDS, subprocess.DEVNULL)
            self.indexed_state_record.write_text(current_state)

    def search(self, document, result_count):
        self.run(
            [
                "query",
                document,
                "--no-rerank",
                "-n",
                str(result_count),
                "--full-path",
                "--line-numbers",
            ],
            SEARCH_TIMEOUT_SECONDS,
        )


def indexed_directories(settings):
    paths = sorted(
        collection["path"] for collection in settings["collections"].values()
    )
    return "indexed markdown, hidden directories excluded:\n" + "\n".join(
        f"  {path}" for path in paths
    )


def parsed_arguments(settings, arguments):
    parser = argparse.ArgumentParser(
        prog=PROGRAM,
        description=DESCRIPTION,
        epilog=f"{indexed_directories(settings)}\n\n{EXAMPLE}",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("-n", "--results", type=int, default=DEFAULT_RESULTS)
    parser.add_argument("lines", nargs="+", metavar="LINE")
    return parser.parse_args(arguments)


def main(settings_path, *arguments):
    settings = json.loads(Path(settings_path).read_text())
    parsed = parsed_arguments(settings, arguments)
    try:
        document = query_document(parsed.lines)
    except InvalidQuery as invalid:
        print(f"{PROGRAM}: {invalid}", file=sys.stderr)
        return INVALID_QUERY_EXIT
    directory = state_directory()
    directory.mkdir(parents=True, exist_ok=True)
    index = KnowledgeIndex(settings, directory)
    try:
        with acquire_search_slot(directory, index.name, settings["concurrentSearches"]):
            index.refresh_when_stale()
            index.search(document, parsed.results)
    except SearchFailed as failed:
        print(f"{PROGRAM}: {failed}", file=sys.stderr)
        return SEARCH_FAILED_EXIT
    return 0


if __name__ == "__main__":
    raise SystemExit(main(*sys.argv[1:]))
