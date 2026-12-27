from __future__ import annotations

import os
import re
import shutil
import subprocess
from collections import namedtuple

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

DirtyPath = namedtuple("DirtyPath", "path changed_at")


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


def dirty_paths_in(working_trees: list[str]) -> list[DirtyPath]:
    git_program = shutil.which("git") or "git"
    running = [(tree, _start_status(git_program, tree)) for tree in working_trees]
    dirty_paths: list[DirtyPath] = []
    for working_tree, status_process in running:
        output, _ = status_process.communicate(timeout=GIT_STATUS_TIMEOUT_SECONDS)
        if status_process.returncode != 0:
            raise RuntimeError(f"git status failed in {working_tree}")
        dirty_paths.extend(_parsed_status(working_tree, output))
    return dirty_paths


def _start_status(git_program: str, working_tree: str) -> subprocess.Popen:
    return subprocess.Popen(
        [git_program, "--no-optional-locks", "-C", working_tree, *STATUS_ARGUMENTS],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        close_fds=False,
        text=True,
    )


def _parsed_status(working_tree: str, output: str) -> list[DirtyPath]:
    head_moved_at = None
    dirty_paths = []
    for entry in output.split("\0"):
        if len(entry) <= 3:
            continue
        path = os.path.join(working_tree, entry[3:]).rstrip(os.sep)
        changed_at = _changed_at(path)
        if entry[0] not in " ?":
            if head_moved_at is None:
                head_moved_at = _head_moved_at(working_tree)
            changed_at = max(changed_at, head_moved_at)
        dirty_paths.append(DirtyPath(path, changed_at))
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
        return os.stat(os.path.join(_git_directory(working_tree), "logs/HEAD")).st_mtime
    except OSError:
        return 0.0


def _git_directory(working_tree: str) -> str:
    git_entry = os.path.join(working_tree, ".git")
    if os.path.isdir(git_entry):
        return git_entry
    with open(git_entry) as pointer:
        target = pointer.read().removeprefix("gitdir:").strip()
    return os.path.normpath(os.path.join(working_tree, target))
