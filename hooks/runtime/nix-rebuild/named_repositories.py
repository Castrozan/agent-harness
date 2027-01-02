from __future__ import annotations

import os
import re

from nix_file_location import is_inside_dotfiles_repository
from worked_repository import enclosing_repository
from watched_working_trees import watched_dirty_entries
from working_tree_dirt import dirty_path_names, is_working_tree, with_submodules

MAIN_CHECKOUT = "~/.dotfiles"
MOST_PATHS_READ_FROM_A_COMMAND = 200
PATH_IN_A_COMMAND_PATTERN = re.compile(r"[\w.~+@-]*/[\w./~+@-]*")


def main_checkout_trees() -> list[str]:
    main_checkout = os.path.realpath(os.path.expanduser(MAIN_CHECKOUT))
    return with_submodules(main_checkout) if is_working_tree(main_checkout) else []


def working_trees_named_by(hook_input: dict) -> list[str]:
    working_directory = hook_input.get("cwd") or os.getcwd()
    home = os.path.expanduser("~")
    command = str(hook_input["tool_input"].get("command", ""))
    command = command.replace("${HOME}", home).replace("$HOME", home)
    named_paths = dict.fromkeys(PATH_IN_A_COMMAND_PATTERN.findall(command))
    candidates = [working_directory] + [
        os.path.join(working_directory, os.path.expanduser(path))
        for path in list(named_paths)[:MOST_PATHS_READ_FROM_A_COMMAND]
    ]
    repositories = dict.fromkeys(map(enclosing_repository, candidates))
    working_trees = [
        working_tree
        for repository in repositories
        if repository is not None
        for working_tree in _trees_of(repository)
    ]
    return list(dict.fromkeys(working_trees))


def _trees_of(repository: str) -> list[str]:
    if is_inside_dotfiles_repository(repository):
        return with_submodules(repository)
    return [repository]


def dirty_paths_before(working_trees: list[str]) -> dict[str, list[str] | None]:
    watched_trees = set(main_checkout_trees())
    other_trees = [tree for tree in working_trees if tree not in watched_trees]
    entries_by_tree = watched_dirty_entries(other_trees)
    return {
        tree: None if entries is None else dirty_path_names(tree, entries)
        for tree, entries in entries_by_tree.items()
    }
