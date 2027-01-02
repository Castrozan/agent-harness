from __future__ import annotations

import os
from collections import namedtuple

from edit_commit import commit_failure_for
from known_dirty_paths import forget_paths, record_author
from nix_file_location import is_inside_dotfiles_repository
from session_scoped_path_ledger import (
    append_path_to_session_ledger,
    read_session_ledger,
)
from session_write_ledger import append_session_write
from shared_branch import current_branch, is_squashed_before_review
from uncommitted_write_status import uncommitted_entries_among

ADVISED_LEDGER_NAME = "automatic-commit-advised"

CommitOutcome = namedtuple("CommitOutcome", "failure advice")


def commit_paths(
    session_id: str,
    working_tree: str,
    paths: list[str],
    keeps_private_words_out: bool = False,
) -> CommitOutcome:
    branch_before = current_branch(working_tree)
    failure = commit_failure_for(working_tree, paths, keeps_private_words_out)
    advice = [_branch_advice(branch_before, current_branch(working_tree))]
    if failure and uncommitted_entries_among(paths):
        return CommitOutcome(" ".join([failure, *filter(None, advice)]), "")
    forget_paths(paths)
    if _is_submodule(working_tree) and is_inside_dotfiles_repository(working_tree):
        append_session_write(session_id, working_tree)
        record_author(session_id, [working_tree])
    advice.append(_first_commit_advice(session_id, working_tree))
    return CommitOutcome("", " ".join(filter(None, advice)))


def _branch_advice(branch_before: str, branch_now: str) -> str:
    if branch_now == branch_before:
        return ""
    left = f"`{branch_before}`, which others share" if branch_before else "no branch"
    return (
        f"The checkout was on {left}, so your edits are on the new branch "
        f"`{branch_now}`. Rename it with `git branch -m NAME`; do not start another."
    )


def _first_commit_advice(session_id: str, working_tree: str) -> str:
    if is_inside_dotfiles_repository(working_tree):
        return ""
    if working_tree in read_session_ledger(ADVISED_LEDGER_NAME, session_id):
        return ""
    append_path_to_session_ledger(ADVISED_LEDGER_NAME, session_id, working_tree)
    advice = (
        "Every edit commits itself, in every repository. To choose a message, commit "
        "in the same command as the edit."
    )
    if not is_squashed_before_review(working_tree):
        return advice
    return (
        f"{advice} Before a merge request, squash in one command, which also runs the "
        "repository's own commit checks: `git reset --soft $(git merge-base HEAD "
        "origin/TARGET) && git commit -m MESSAGE`."
    )


def _is_submodule(working_tree: str) -> bool:
    git_entry = os.path.join(working_tree, ".git")
    if os.path.isdir(git_entry):
        return False
    with open(git_entry) as pointer:
        git_directory = pointer.read()
    return git_directory.rfind("/modules/") > git_directory.rfind("/worktrees/")
