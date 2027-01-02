from __future__ import annotations

import os
from collections import namedtuple

from known_dirty_paths import NOBODY, known_dirty_paths
from named_repositories import main_checkout_trees
from shell_command_windows import (
    NAMES_THE_PATH,
    ShellWindow,
    claim_of,
    may_settle,
    open_windows,
    rivals_for,
)
from worked_repository import is_busy_with_an_operation
from working_tree_changes import (
    WorkingTreeChanges,
    read_observations,
    write_observations,
)
from working_tree_dirt import DirtyPath, dirty_paths_by_tree, is_working_tree

OBSERVATIONS_NAME = "attributed-working-trees"

ShellChange = namedtuple(
    "ShellChange", "working_tree path claim is_new was_dirty is_contested"
)


def changes_left_to(window: ShellWindow) -> list[ShellChange]:
    return _changes_in_the_main_checkout(window) + _changes_elsewhere(window)


def _changes_in_the_main_checkout(window: ShellWindow) -> list[ShellChange]:
    found = []
    with known_dirty_paths() as author_by_path:
        changes = WorkingTreeChanges(
            main_checkout_trees(), read_observations(OBSERVATIONS_NAME)
        )
        dirty_by_tree = dirty_paths_by_tree(changes.changed_trees)
        _forget_clean_paths(author_by_path, dirty_by_tree)
        windows = open_windows()
        for working_tree, dirty_paths in dirty_by_tree.items():
            for dirty in dirty_paths:
                if dirty.path in author_by_path:
                    continue
                if may_settle(window, dirty, working_tree, windows):
                    author_by_path[dirty.path] = window.session_id
                    found.append(_change_by(window, dirty, working_tree, False))
                elif any(other.opened_at <= dirty.changed_at for other in windows):
                    changes.observations.pop(working_tree, None)
                else:
                    author_by_path[dirty.path] = NOBODY
    write_observations(OBSERVATIONS_NAME, changes.observations)
    return found


def _forget_clean_paths(
    author_by_path: dict, dirty_by_tree: dict[str, list[DirtyPath]]
) -> None:
    still_dirty = {
        dirty.path for dirty_paths in dirty_by_tree.values() for dirty in dirty_paths
    }
    for path in list(author_by_path):
        if path not in still_dirty and _enclosing_working_tree(path) in dirty_by_tree:
            del author_by_path[path]


def _enclosing_working_tree(path: str) -> str:
    candidate = os.path.dirname(path)
    while not is_working_tree(candidate) and candidate != os.path.dirname(candidate):
        candidate = os.path.dirname(candidate)
    return candidate


def _changes_elsewhere(window: ShellWindow) -> list[ShellChange]:
    working_trees = [
        tree
        for tree in window.dirty_before
        if is_working_tree(tree) and not is_busy_with_an_operation(tree)
    ]
    dirty_by_tree = dirty_paths_by_tree(working_trees, skips_unreadable_trees=True)
    if not any(dirty_by_tree.values()):
        return []
    windows = open_windows()
    found = []
    with known_dirty_paths() as author_by_path:
        _forget_clean_paths(author_by_path, dirty_by_tree)
        for working_tree, dirty_paths in dirty_by_tree.items():
            dirty_before = window.dirty_before[working_tree]
            known_before = set(dirty_before or ())
            for dirty in dirty_paths:
                if window.opened_at > dirty.changed_at:
                    continue
                has_rivals = bool(rivals_for(window, dirty, working_tree, windows))
                if not may_settle(window, dirty, working_tree, windows):
                    if has_rivals and dirty.is_new:
                        author_by_path.setdefault(dirty.path, NOBODY)
                    continue
                was_dirty = dirty_before is None or dirty.path in known_before
                is_contested = has_rivals or author_by_path.get(dirty.path) == NOBODY
                change = _change_by(
                    window, dirty, working_tree, was_dirty, is_contested
                )
                if not was_dirty or change.claim == NAMES_THE_PATH:
                    found.append(change)
    return found


def _change_by(
    window: ShellWindow,
    dirty: DirtyPath,
    working_tree: str,
    was_dirty: bool,
    is_contested: bool = False,
) -> ShellChange:
    return ShellChange(
        working_tree,
        dirty.path,
        claim_of(window, dirty.path, working_tree),
        dirty.is_new,
        was_dirty,
        is_contested,
    )
