from __future__ import annotations

import os
import subprocess

GIT_QUERY_TIMEOUT_SECONDS = 5


def uncommitted_entries_among(written_paths: list[str]) -> list[str]:
    written_paths_by_working_tree: dict[str, list[str]] = {}
    for written_path in written_paths:
        working_tree = _enclosing_working_tree(written_path)
        if working_tree is not None:
            written_paths_by_working_tree.setdefault(working_tree, []).append(
                written_path
            )

    uncommitted_entries: list[str] = []
    for working_tree, working_tree_paths in written_paths_by_working_tree.items():
        uncommitted_entries.extend(
            _uncommitted_paths(working_tree, working_tree_paths, [])
        )
        uncommitted_entries.extend(_unrecorded_submodule_commits(working_tree))
    return sorted(set(uncommitted_entries))


def _enclosing_working_tree(path: str) -> str | None:
    existing_directory = os.path.abspath(path)
    while not os.path.isdir(existing_directory):
        parent = os.path.dirname(existing_directory)
        if parent == existing_directory:
            return None
        existing_directory = parent
    return _git_output(existing_directory, ["rev-parse", "--show-toplevel"]) or None


def _unrecorded_submodule_commits(working_tree: str) -> list[str]:
    unrecorded: list[str] = []
    submodule = working_tree
    superproject = _superproject_of(submodule)
    while superproject:
        unrecorded.extend(
            _uncommitted_paths(superproject, [submodule], ["--ignore-submodules=dirty"])
        )
        submodule = superproject
        superproject = _superproject_of(submodule)
    return unrecorded


def _superproject_of(working_tree: str) -> str:
    return _git_output(working_tree, ["rev-parse", "--show-superproject-working-tree"])


def _uncommitted_paths(
    working_tree: str, paths: list[str], status_options: list[str]
) -> list[str]:
    status = _git_output(
        working_tree,
        [
            "status",
            "--porcelain=v1",
            "-z",
            "--untracked-files=all",
            "--no-renames",
            *status_options,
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
    try:
        completed = subprocess.run(
            ["git", "-C", working_tree, *arguments],
            capture_output=True,
            text=True,
            timeout=GIT_QUERY_TIMEOUT_SECONDS,
        )
    except (OSError, subprocess.SubprocessError):
        return ""
    if completed.returncode != 0:
        return ""
    return completed.stdout.rstrip("\n")
