from __future__ import annotations

import os
import re

from nix_file_location import is_inside_dotfiles_repository
from working_tree_dirt import git_directory_of

SHARED_BRANCH_PATTERN = re.compile(r"main|master|develop|dev|release(/.*)?")
OPENED_BRANCH_NAME_FORMAT = "edits-%Y%m%d-%H%M%S"
BRANCH_MOVES_READ = 10
MOVE_THAT_LANDS_LOCAL_WORK = re.compile(
    r"edit:|commit( \(\w+\))?:|.*\(finish\):|merge (?!origin/|upstream/)"
)


def needs_a_branch(working_tree: str) -> bool:
    if is_inside_dotfiles_repository(working_tree):
        return False
    branch = current_branch(working_tree)
    if not branch:
        return True
    return (
        _is_shared(branch)
        and _belongs_to_others(working_tree)
        and not _takes_direct_commits(working_tree, branch)
    )


def is_squashed_before_review(working_tree: str) -> bool:
    return not _is_shared(current_branch(working_tree)) and _belongs_to_others(
        working_tree
    )


def current_branch(working_tree: str) -> str:
    with open(os.path.join(git_directory_of(working_tree), "HEAD")) as head:
        reference = head.read().strip()
    prefix = "ref: refs/heads/"
    return reference.removeprefix(prefix) if reference.startswith(prefix) else ""


def _is_shared(branch: str) -> bool:
    return bool(SHARED_BRANCH_PATTERN.fullmatch(branch))


def _belongs_to_others(working_tree: str) -> bool:
    from personal_repository_policy import is_personal_remote, remote_urls_by_name

    if is_inside_dotfiles_repository(working_tree):
        return False
    remote_urls = remote_urls_by_name(working_tree).values()
    return bool(remote_urls) and not any(map(is_personal_remote, remote_urls))


def _takes_direct_commits(working_tree: str, branch: str) -> bool:
    moves = _recent_moves_of(working_tree, branch)
    landings = list(filter(MOVE_THAT_LANDS_LOCAL_WORK.match, moves))
    return len(landings) > len(moves) / 2


def _recent_moves_of(working_tree: str, branch: str) -> list[str]:
    branch_log = os.path.join(
        _common_directory_of(working_tree), "logs/refs/heads", branch
    )
    try:
        with open(branch_log, errors="replace") as log:
            entries = log.readlines()[-BRANCH_MOVES_READ:]
    except OSError:
        return []
    return [entry.partition("\t")[2] for entry in entries]


def _common_directory_of(working_tree: str) -> str:
    git_directory = git_directory_of(working_tree)
    try:
        with open(os.path.join(git_directory, "commondir")) as pointer:
            return os.path.normpath(os.path.join(git_directory, pointer.read().strip()))
    except OSError:
        return git_directory
