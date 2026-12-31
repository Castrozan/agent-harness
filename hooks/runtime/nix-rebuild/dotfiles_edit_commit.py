from __future__ import annotations

import fcntl
import hashlib
import os
import re
import subprocess
import time

from git_program import git_program
from hook_state_directory import hook_state_directory

GIT_COMMAND_TIMEOUT_SECONDS = 60
COLLISION_ATTEMPTS = 25
COLLISION_RETRY_SECONDS = 0.2
COLLISION_MARKERS = ("index.lock", "cannot lock ref")
TEST_DIRECTORY_NAMES = frozenset({"__tests__", "tests"})


def commit_failure_for(working_tree: str, paths: list[str]) -> str:
    tree_digest = hashlib.sha256(working_tree.encode()).hexdigest()[:16]
    queue_path = os.path.join(
        hook_state_directory(), f"dotfiles-edit-commit-{tree_digest}.lock"
    )
    with open(queue_path, "w") as commit_queue:
        fcntl.flock(commit_queue, fcntl.LOCK_EX)
        return _commit_failure_while_queued(working_tree, paths)


def _commit_failure_while_queued(working_tree: str, paths: list[str]) -> str:
    subject = commit_subject_for(working_tree, paths)
    failure = ""
    for _ in range(COLLISION_ATTEMPTS):
        failure = _git_failure(working_tree, ["add", "--", *paths]) or _git_failure(
            working_tree, ["commit", "--quiet", "-m", subject, "--", *paths]
        )
        if not any(marker in failure for marker in COLLISION_MARKERS):
            return failure
        time.sleep(COLLISION_RETRY_SECONDS)
    return failure


def commit_subject_for(working_tree: str, paths: list[str]) -> str:
    first_path = os.path.relpath(paths[0], working_tree)
    owning_directory = os.path.basename(os.path.dirname(first_path)) or (
        os.path.basename(working_tree)
    )
    scope = re.sub(r"[^a-z0-9]+", "-", owning_directory.lower()).strip("-") or "repo"
    other_path_count = len(paths) - 1
    others = f" and {other_path_count} more" if other_path_count else ""
    file_name = " ".join(os.path.basename(first_path).split())
    return f"{_commit_type_for(first_path)}({scope}): update {file_name}{others}"


def _commit_type_for(relative_path: str) -> str:
    if TEST_DIRECTORY_NAMES & set(relative_path.split(os.sep)):
        return "test"
    if relative_path.endswith(".md"):
        return "docs"
    return "chore"


def _git_failure(working_tree: str, arguments: list[str]) -> str:
    try:
        completed = subprocess.run(
            [git_program(), "--literal-pathspecs", "-C", working_tree, *arguments],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=GIT_COMMAND_TIMEOUT_SECONDS,
            env={**os.environ, "GIT_REFLOG_ACTION": "edit"},
        )
    except subprocess.TimeoutExpired:
        return f"git {arguments[0]} exceeded {GIT_COMMAND_TIMEOUT_SECONDS} seconds"
    if completed.returncode == 0:
        return ""
    return (completed.stderr.strip() or completed.stdout.strip())[-600:] or (
        f"git {arguments[0]} exited {completed.returncode}"
    )
