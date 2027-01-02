from __future__ import annotations

import os
import subprocess

from git_program import git_program

GIT_QUERY_TIMEOUT_SECONDS = 5
UNMERGED_STATUS_CODES = frozenset({"DD", "AU", "UD", "UA", "DU", "AA", "UU"})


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


def awaits_repair(path: str) -> bool:
    resolved_path = os.path.realpath(path)
    working_tree = _enclosing_working_tree(resolved_path)
    if working_tree is None:
        return False
    status = _git_output(
        working_tree,
        ["status", "--porcelain=v1", "--no-renames", "--", resolved_path],
    )
    if len(status) <= 3:
        return False
    fully_staged = status[0] not in " ?" and status[1] == " "
    return fully_staged or status[:2] in UNMERGED_STATUS_CODES


def is_submodule_pin(path: str) -> bool:
    return os.path.isdir(path) and os.path.exists(os.path.join(path, ".git"))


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
            "--ignore-submodules=dirty",
            "--",
            *paths,
        ],
    )
    return [
        os.path.join(working_tree, entry[3:].rstrip(os.sep))
        for entry in status.split("\0")
        if len(entry) > 3
    ]


def _git_output(working_tree: str, arguments: list[str]) -> str:
    completed = subprocess.run(
        [
            git_program(),
            "--no-optional-locks",
            "--literal-pathspecs",
            "-C",
            working_tree,
            *arguments,
        ],
        capture_output=True,
        text=True,
        timeout=GIT_QUERY_TIMEOUT_SECONDS,
        check=True,
    )
    return completed.stdout.rstrip("\n")
