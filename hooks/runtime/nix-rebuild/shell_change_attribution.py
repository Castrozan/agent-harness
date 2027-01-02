from __future__ import annotations

import os
from collections import namedtuple

from known_dirty_paths import NOBODY, known_dirty_paths
from named_repositories import main_checkout_trees
from shell_command_windows import (
    NAMES_THE_PATH,
    ShellWindow,
    claim_of,
)
from worked_repository import is_busy_with_an_operation
from working_tree_dirt import DirtyPath, is_working_tree
from working_trees_now import WorkingTreesNow

ShellChange = namedtuple(
    "ShellChange", "working_tree path claim is_new was_dirty is_contested"
)


def changes_left_to(window: ShellWindow, now: WorkingTreesNow) -> list[ShellChange]:
    return _changes_in_the_main_checkout(window, now) + _changes_elsewhere(window, now)


def _changes_in_the_main_checkout(
    window: ShellWindow, now: WorkingTreesNow
) -> list[ShellChange]:
    found = []
    with known_dirty_paths() as author_by_path:
        dirty_by_tree = now.dirty_by_tree(main_checkout_trees())
        _forget_clean_paths(author_by_path, dirty_by_tree)
        for working_tree, dirty_paths in dirty_by_tree.items():
            for dirty in dirty_paths:
                if dirty.path in author_by_path:
                    continue
                if now.may_settle(window, dirty, working_tree):
                    author_by_path[dirty.path] = window.session_id
                    found.append(_change_by(window, dirty, working_tree, False))
                elif not any(
                    other.opened_at <= dirty.changed_at
                    for other in now.open_windows()
                ):
                    author_by_path[dirty.path] = NOBODY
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


def _changes_elsewhere(
    window: ShellWindow, now: WorkingTreesNow
) -> list[ShellChange]:
    working_trees = [
        tree
        for tree in window.dirty_before
        if is_working_tree(tree) and not is_busy_with_an_operation(tree)
    ]
    dirty_by_tree = now.dirty_by_tree(working_trees, skips_unreadable_trees=True)
    if not any(dirty_by_tree.values()):
        return []
    found = []
    with known_dirty_paths() as author_by_path:
        _forget_clean_paths(author_by_path, dirty_by_tree)
        for working_tree, dirty_paths in dirty_by_tree.items():
            dirty_before = window.dirty_before[working_tree]
            known_before = set(dirty_before or ())
            for dirty in dirty_paths:
                if window.opened_at > dirty.changed_at:
                    continue
                was_dirty = dirty_before is None or dirty.path in known_before
                if (
                    was_dirty
                    and (not dirty.is_new or dirty.path in author_by_path)
                    and claim_of(window, dirty.path, working_tree) != NAMES_THE_PATH
                ):
                    continue
                has_rivals = now.has_rivals(window, dirty, working_tree)
                if not now.may_settle(window, dirty, working_tree):
                    if has_rivals and dirty.is_new:
                        author_by_path.setdefault(dirty.path, NOBODY)
                    continue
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
