from __future__ import annotations

import os
import re
import subprocess
import time

GIT_COMMIT_TIMEOUT_SECONDS = 6
INDEX_LOCK_ATTEMPTS = 10
INDEX_LOCK_RETRY_SECONDS = 0.2
INDEX_LOCK_MARKER = "index.lock"
TEST_DIRECTORY_NAMES = frozenset({"__tests__", "tests"})


def commit_failure_for(working_tree: str, paths: list[str]) -> str:
    subject = commit_subject_for(working_tree, paths)
    failure = ""
    for _ in range(INDEX_LOCK_ATTEMPTS):
        failure = _git_failure(working_tree, ["add", "--", *paths]) or _git_failure(
            working_tree, ["commit", "--quiet", "-m", subject, "--", *paths]
        )
        if INDEX_LOCK_MARKER not in failure:
            return failure
        time.sleep(INDEX_LOCK_RETRY_SECONDS)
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
            ["git", "--literal-pathspecs", "-C", working_tree, *arguments],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=GIT_COMMIT_TIMEOUT_SECONDS,
        )
    except subprocess.TimeoutExpired:
        return f"git {arguments[0]} exceeded {GIT_COMMIT_TIMEOUT_SECONDS} seconds"
    if completed.returncode == 0:
        return ""
    return (completed.stderr.strip() or completed.stdout.strip())[-600:] or (
        f"git {arguments[0]} exited {completed.returncode}"
    )
