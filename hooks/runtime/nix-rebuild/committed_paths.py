from __future__ import annotations

import os

from direct_program import DirectProgram
from git_program import git_program
from working_tree_dirt import GIT_STATUS_TIMEOUT_SECONDS, git_directory_of

BYTES_HOLDING_THE_LAST_MOVE = 8192
DIFFERENCE_ARGUMENTS = (
    "diff-index",
    "--cached",
    "--name-only",
    "--no-renames",
    "--no-ext-diff",
    "--ignore-submodules=none",
    "-z",
)


def head_of(working_tree: str) -> str | None:
    log_path = os.path.join(git_directory_of(working_tree), "logs/HEAD")
    try:
        with open(log_path, "rb") as log:
            log.seek(max(0, os.path.getsize(log_path) - BYTES_HOLDING_THE_LAST_MOVE))
            last_move = log.read().splitlines()[-1]
    except (OSError, IndexError):
        return None
    hashes = last_move.partition(b"\t")[0].split(b" ")
    return hashes[1].decode("ascii", "replace") if len(hashes) > 1 else None


def paths_moved_by_commits(
    heads_by_tree: dict[str, tuple[str | None, str | None]],
) -> dict[str, list[str] | None]:
    running = {
        tree: [_start_difference(tree, head) for head in dict.fromkeys(heads)]
        for tree, heads in heads_by_tree.items()
        if all(heads)
    }
    return {
        tree: _differing_paths(running[tree]) if tree in running else None
        for tree in heads_by_tree
    }


def _start_difference(working_tree: str, head: str) -> DirectProgram:
    return DirectProgram(
        [
            git_program(),
            "--no-optional-locks",
            "-C",
            working_tree,
            *DIFFERENCE_ARGUMENTS,
            head,
            "--",
        ]
    )


def _differing_paths(differences: list[DirectProgram]) -> list[str] | None:
    paths = []
    readable = True
    for difference in differences:
        try:
            exit_status, output, _ = difference.finish(GIT_STATUS_TIMEOUT_SECONDS)
        except TimeoutError:
            exit_status, output = 1, ""
        readable = readable and exit_status == 0
        paths += filter(None, output.split("\0"))
    return paths if readable else None
