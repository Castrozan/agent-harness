from __future__ import annotations

from shell_command_windows import ShellWindow, open_windows
from watched_working_trees import watched_dirty_entries
from working_tree_dirt import DirtyPath, dirty_paths_of


class WorkingTreesNow:
    def __init__(self):
        self.look_again()

    def look_again(self) -> None:
        self._dirty_by_tree = {}
        self._windows = None

    def leave_out(self, window: ShellWindow) -> None:
        if self._windows is not None:
            self._windows = [
                other for other in self._windows if other.path != window.path
            ]

    def open_windows(self) -> list[ShellWindow]:
        if self._windows is None:
            self._windows = open_windows()
        return self._windows

    def dirty_by_tree(
        self, working_trees: list[str], skips_unreadable_trees: bool = False
    ) -> dict[str, list[DirtyPath]]:
        unseen = [tree for tree in working_trees if tree not in self._dirty_by_tree]
        entries_by_tree = watched_dirty_entries(unseen, asks_twice=True)
        for tree, entries in entries_by_tree.items():
            self._dirty_by_tree[tree] = (
                None if entries is None else dirty_paths_of(tree, entries)
            )
        unreadable = [
            tree for tree in working_trees if self._dirty_by_tree[tree] is None
        ]
        if unreadable and not skips_unreadable_trees:
            raise RuntimeError(f"git status failed in {unreadable[0]}")
        return {
            tree: self._dirty_by_tree[tree]
            for tree in working_trees
            if tree not in unreadable
        }
