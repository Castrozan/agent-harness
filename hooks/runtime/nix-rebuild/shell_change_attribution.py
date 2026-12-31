from __future__ import annotations

import os

from dotfiles_write_ledger import append_dotfiles_write
from known_dirty_paths import NOBODY, known_dirty_paths
from nix_file_location import enclosing_dotfiles_repository
from shell_command_windows import author_of_change, open_windows
from shell_simple_commands import simple_commands_in
from working_tree_changes import (
    WorkingTreeChanges,
    read_observations,
    write_observations,
)
from working_tree_dirt import dirty_paths_in, is_working_tree, with_submodules

MAIN_CHECKOUT = "~/.dotfiles"
OBSERVATIONS_NAME = "attributed-working-trees"


def record_changes_made_by(session_id: str, hook_input: dict) -> list[str]:
    monitored_trees = _main_checkout_trees()
    other_trees = _other_trees_named_by(hook_input, monitored_trees)
    newly_attributed = []
    with known_dirty_paths() as author_by_path:
        remembered = read_observations(OBSERVATIONS_NAME)
        changes = WorkingTreeChanges(monitored_trees, remembered)
        working_trees = changes.changed_trees + other_trees
        dirty_paths = dirty_paths_in(working_trees)
        _forget_clean_paths(author_by_path, working_trees, dirty_paths)
        windows = open_windows()
        for path, changed_at in dirty_paths:
            if path in author_by_path:
                continue
            author = author_of_change(changed_at, windows)
            if author is None:
                author_by_path[path] = NOBODY
            elif author == session_id:
                author_by_path[path] = session_id
                append_dotfiles_write(session_id, path)
                newly_attributed.append(path)
    write_observations(OBSERVATIONS_NAME, changes.observations)
    return newly_attributed


def _forget_clean_paths(
    author_by_path: dict, working_trees: list[str], dirty_paths: list
) -> None:
    still_dirty = {dirty.path for dirty in dirty_paths}
    scanned = set(working_trees)
    for path in list(author_by_path):
        if path not in still_dirty and _enclosing_working_tree(path) in scanned:
            del author_by_path[path]


def _main_checkout_trees() -> list[str]:
    main_checkout = os.path.realpath(os.path.expanduser(MAIN_CHECKOUT))
    return with_submodules(main_checkout) if is_working_tree(main_checkout) else []


def _other_trees_named_by(hook_input: dict, monitored_trees: list[str]) -> list[str]:
    named_trees = [
        tree
        for checkout in _other_checkouts_named_by(hook_input)
        for tree in with_submodules(checkout)
    ]
    return [tree for tree in dict.fromkeys(named_trees) if tree not in monitored_trees]


def _other_checkouts_named_by(hook_input: dict) -> list[str]:
    working_directory = hook_input.get("cwd") or os.getcwd()
    tool_input = hook_input.get("tool_input")
    command = tool_input.get("command", "") if isinstance(tool_input, dict) else ""
    words = {word for words in simple_commands_in(str(command)) for word in words}
    named_paths = [working_directory] + [
        os.path.join(working_directory, os.path.expanduser(word))
        for word in words
        if "/" in word
    ]
    checkouts = []
    for path in named_paths:
        if not os.path.exists(path):
            continue
        checkout = enclosing_dotfiles_repository(os.path.realpath(path))
        if checkout is not None:
            checkouts.append(checkout)
    return checkouts


def _enclosing_working_tree(path: str) -> str:
    candidate = os.path.dirname(path)
    while not is_working_tree(candidate) and candidate != os.path.dirname(candidate):
        candidate = os.path.dirname(candidate)
    return candidate
