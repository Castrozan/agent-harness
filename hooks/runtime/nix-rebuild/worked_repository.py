from __future__ import annotations

import os

from nix_file_location import is_inside_dotfiles_repository

TEMPORARY_ROOTS = ("/tmp", "/private/tmp", "/var/folders", "/private/var/folders")
UNFINISHED_OPERATION_MARKERS = (
    "MERGE_HEAD",
    "CHERRY_PICK_HEAD",
    "REVERT_HEAD",
    "rebase-merge",
    "rebase-apply",
    "BISECT_LOG",
)


def enclosing_repository(path: str) -> str | None:
    candidate = os.path.realpath(path)
    if candidate.startswith(tuple(root + os.sep for root in TEMPORARY_ROOTS)):
        return None
    while not os.path.exists(os.path.join(candidate, ".git")):
        parent = os.path.dirname(candidate)
        if parent == candidate:
            return None
        candidate = parent
    return candidate


def is_inside_a_repository(path: str) -> bool:
    return enclosing_repository(path) is not None


def is_busy_with_an_operation(working_tree: str) -> bool:
    from working_tree_dirt import git_directory_of

    if is_inside_dotfiles_repository(working_tree):
        return False
    git_directory = git_directory_of(working_tree)
    return any(
        os.path.exists(os.path.join(git_directory, marker))
        for marker in UNFINISHED_OPERATION_MARKERS
    )
