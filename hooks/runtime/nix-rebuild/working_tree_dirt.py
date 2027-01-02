from __future__ import annotations

import os
import re
from collections import namedtuple

from direct_program import DirectProgram
from git_program import git_program

GIT_STATUS_TIMEOUT_SECONDS = 5
SUBMODULE_PATH_PATTERN = re.compile(r"^\s*path\s*=\s*(.+?)\s*$", re.MULTILINE)
STATUS_ARGUMENTS = (
    "status",
    "--porcelain=v1",
    "-z",
    "--no-renames",
    "--untracked-files=all",
    "--ignore-submodules=dirty",
)

DirtyPath = namedtuple("DirtyPath", "path changed_at is_new")


def with_submodules(working_tree: str) -> list[str]:
    try:
        with open(os.path.join(working_tree, ".gitmodules")) as declarations:
            relative_paths = SUBMODULE_PATH_PATTERN.findall(declarations.read())
    except OSError:
        return [working_tree]
    submodules = [os.path.join(working_tree, path) for path in relative_paths]
    return [working_tree, *filter(is_working_tree, submodules)]


def is_working_tree(path: str) -> bool:
    return os.path.exists(os.path.join(path, ".git"))


def dirty_entries_by_tree(
    asked_paths: dict[str, list[str]],
) -> dict[str, list[str] | None]:
    program = git_program()
    running = [
        (tree, _start_status(program, tree, paths))
        for tree, paths in asked_paths.items()
    ]
    entries_by_tree = {}
    for working_tree, status in running:
        try:
            exit_status, output, _ = status.finish(GIT_STATUS_TIMEOUT_SECONDS)
        except TimeoutError:
            exit_status, output = 1, ""
        entries_by_tree[working_tree] = (
            [entry for entry in output.split("\0") if len(entry) > 3]
            if exit_status == 0
            else None
        )
    return entries_by_tree


def _start_status(program: str, working_tree: str, paths: list[str]) -> DirectProgram:
    limit = ["--", *(f"./{path}" for path in paths)] if paths else []
    return DirectProgram(
        [
            program,
            "--no-optional-locks",
            "--literal-pathspecs",
            "-C",
            working_tree,
            *STATUS_ARGUMENTS,
            *limit,
        ]
    )


def dirty_path_names(working_tree: str, entries: list[str]) -> list[str]:
    return [os.path.join(working_tree, entry[3:]).rstrip(os.sep) for entry in entries]


def dirty_paths_of(working_tree: str, entries: list[str]) -> list[DirtyPath]:
    head_moved_at = None
    dirty_paths = []
    for entry, path in zip(entries, dirty_path_names(working_tree, entries)):
        changed_at = _changed_at(path)
        if entry[0] not in " ?":
            if head_moved_at is None:
                head_moved_at = _head_moved_at(working_tree)
            changed_at = max(changed_at, head_moved_at)
        dirty_paths.append(DirtyPath(path, changed_at, entry[:2] == "??"))
    return dirty_paths


def _changed_at(path: str) -> float:
    if os.path.isdir(path) and is_working_tree(path):
        return _head_moved_at(path)
    try:
        return os.lstat(path).st_ctime
    except OSError:
        return _nearest_directory_changed_at(os.path.dirname(path))


def _nearest_directory_changed_at(directory: str) -> float:
    while not os.path.isdir(directory):
        directory = os.path.dirname(directory)
    return os.stat(directory).st_mtime


def _head_moved_at(working_tree: str) -> float:
    try:
        return os.stat(
            os.path.join(git_directory_of(working_tree), "logs/HEAD")
        ).st_mtime
    except OSError:
        return 0.0


def git_directory_of(working_tree: str) -> str:
    git_entry = os.path.join(working_tree, ".git")
    if os.path.isdir(git_entry):
        return git_entry
    with open(git_entry) as pointer:
        target = pointer.read().removeprefix("gitdir:").strip()
    return os.path.normpath(os.path.join(working_tree, target))
