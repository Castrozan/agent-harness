from __future__ import annotations

import fcntl
import hashlib
import os
import re
import signal
import subprocess
import time
from contextlib import suppress

from git_program import git_program
from hook_state_directory import hook_state_directory
from shared_branch import (
    OPENED_BRANCH_NAME_FORMAT,
    is_squashed_before_review,
    needs_a_branch,
)

GIT_COMMAND_TIMEOUT_SECONDS = 8
COLLISION_ATTEMPTS = 25
COLLISION_RETRY_SECONDS = 0.2
COLLISION_MARKERS = ("index.lock", "cannot lock ref")
TEST_DIRECTORY_NAMES = frozenset({"__tests__", "tests"})
PATHS_FROM_INPUT = ("--pathspec-from-file=-", "--pathspec-file-nul")


def commit_failure_for(
    working_tree: str, paths: list[str], keeps_private_words_out: bool = False
) -> str:
    tree_digest = hashlib.sha256(working_tree.encode()).hexdigest()[:16]
    queue_path = os.path.join(hook_state_directory(), f"edit-commit-{tree_digest}.lock")
    with open(queue_path, "w") as commit_queue:
        fcntl.flock(commit_queue, fcntl.LOCK_EX)
        return _commit_failure_while_queued(
            working_tree, paths, keeps_private_words_out
        )


def _commit_failure_while_queued(
    working_tree: str, paths: list[str], keeps_private_words_out: bool
) -> str:
    failure = ""
    for _ in range(COLLISION_ATTEMPTS):
        failure = (
            _staging_failure(working_tree, paths)
            or (keeps_private_words_out and _private_word_failure(working_tree, paths))
            or _branch_failure(working_tree)
            or _commit_failure(working_tree, paths)
        )
        if not any(marker in failure for marker in COLLISION_MARKERS):
            return failure
        time.sleep(COLLISION_RETRY_SECONDS)
    return failure


def _staging_failure(working_tree: str, paths: list[str]) -> str:
    present_paths = [path for path in paths if os.path.lexists(path)]
    if not present_paths:
        return ""
    return _git_failure(working_tree, ["add"], present_paths)


def _branch_failure(working_tree: str) -> str:
    if not needs_a_branch(working_tree):
        return ""
    branch = time.strftime(OPENED_BRANCH_NAME_FORMAT)
    return _git_failure(working_tree, ["switch", "--quiet", "--create", branch])


def _commit_failure(working_tree: str, paths: list[str]) -> str:
    subject = commit_subject_for(working_tree, paths)
    arguments = ["commit", "--quiet", "-m", subject]
    if is_squashed_before_review(working_tree):
        arguments.append("--no-verify")
    return _git_failure(working_tree, arguments, paths)


def _private_word_failure(working_tree: str, paths: list[str]) -> str:
    from personal_repository_policy import (
        find_prohibited_word,
        path_is_in_public_personal_repository,
    )
    from prohibited_words_guard_handler import load_prohibited_words

    if not path_is_in_public_personal_repository(working_tree):
        return ""
    staged = subprocess.run(
        [git_program(), "--literal-pathspecs", "-C", working_tree, "diff"]
        + ["--cached", "--unified=0", "--no-color", "--no-ext-diff", "--", *paths],
        capture_output=True,
        text=True,
        errors="replace",
        timeout=GIT_COMMAND_TIMEOUT_SECONDS,
    )
    added_lines = [line for line in staged.stdout.splitlines() if line[:1] == "+"]
    word = find_prohibited_word(load_prohibited_words(), "\n".join(added_lines))
    if not word:
        return ""
    return f"the word '{word}' must not reach a public repository, so remove it"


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


def _git_failure(
    working_tree: str, arguments: list[str], paths: list[str] | None = None
) -> str:
    from_input = PATHS_FROM_INPUT if paths else ()
    process = subprocess.Popen(
        [git_program(), "--literal-pathspecs", "-C", working_tree]
        + [*arguments, *from_input],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        errors="surrogateescape",
        env={**os.environ, "GIT_REFLOG_ACTION": "edit"},
        start_new_session=True,
    )
    try:
        output, errors = process.communicate(
            "\0".join(paths or ()), GIT_COMMAND_TIMEOUT_SECONDS
        )
    except subprocess.TimeoutExpired:
        with suppress(ProcessLookupError, PermissionError):
            os.killpg(process.pid, signal.SIGTERM)
        if process.wait() == 0:
            return ""
        return (
            f"git {arguments[0]} took over {GIT_COMMAND_TIMEOUT_SECONDS} seconds, "
            "probably in this repository's own checks, so run it yourself in the "
            "background"
        )
    if process.returncode == 0:
        return ""
    return (errors.strip() or output.strip())[-600:] or (
        f"git {arguments[0]} exited {process.returncode}"
    )
