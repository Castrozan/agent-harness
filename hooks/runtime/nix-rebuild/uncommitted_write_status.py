from __future__ import annotations

import os
import subprocess

GIT_QUERY_TIMEOUT_SECONDS = 5


def uncommitted_entries_among(written_paths: list[str]) -> list[str]:
    uncommitted_entries: list[str] = []
    for entries in uncommitted_entries_by_working_tree(written_paths).values():
        uncommitted_entries.extend(entries)
    return sorted(set(uncommitted_entries))


def uncommitted_entries_by_working_tree(
    written_paths: list[str],
) -> dict[str, list[str]]:
    written_paths_by_working_tree: dict[str, list[str]] = {}
    for written_path in map(os.path.realpath, written_paths):
        working_tree = _enclosing_working_tree(written_path)
        if working_tree is not None:
            written_paths_by_working_tree.setdefault(working_tree, []).append(
                written_path
            )
    entries_by_working_tree = {
        working_tree: _uncommitted_paths(working_tree, working_tree_paths)
        for working_tree, working_tree_paths in written_paths_by_working_tree.items()
    }
    return {
        working_tree: entries
        for working_tree, entries in entries_by_working_tree.items()
        if entries
    }


def is_fully_staged(path: str) -> bool:
    resolved_path = os.path.realpath(path)
    working_tree = _enclosing_working_tree(resolved_path)
    if working_tree is None:
        return False
    status = _git_output(
        working_tree,
        ["status", "--porcelain=v1", "--no-renames", "--", resolved_path],
    )
    return len(status) > 3 and status[0] not in " ?" and status[1] == " "


def _enclosing_working_tree(resolved_path: str) -> str | None:
    candidate = os.path.dirname(resolved_path)
    while not os.path.exists(os.path.join(candidate, ".git")):
        parent = os.path.dirname(candidate)
        if parent == candidate:
            return None
        candidate = parent
    return candidate


def _uncommitted_paths(working_tree: str, paths: list[str]) -> list[str]:
    status = _git_output(
        working_tree,
        [
            "status",
            "--porcelain=v1",
            "-z",
            "--untracked-files=all",
            "--no-renames",
            "--",
            *paths,
        ],
    )
    return [
        os.path.join(working_tree, entry[3:])
        for entry in status.split("\0")
        if len(entry) > 3
    ]


def _git_output(working_tree: str, arguments: list[str]) -> str:
    completed = subprocess.run(
        ["git", "--literal-pathspecs", "-C", working_tree, *arguments],
        capture_output=True,
        text=True,
        timeout=GIT_QUERY_TIMEOUT_SECONDS,
        check=True,
    )
    return completed.stdout.rstrip("\n")
