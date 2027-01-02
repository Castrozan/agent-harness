from __future__ import annotations

from path_claims import PathClaims
from shell_command_windows import ShellWindow, open_windows
from watched_working_trees import watched_dirty_entries
from working_tree_dirt import DirtyPath, dirty_paths_of


class WorkingTreesNow:
    def __init__(self):
        self.look_again()

    def look_again(self) -> None:
        self._dirty_by_tree = {}
        self._windows = None
        self._closed_paths = set()
        self._claims_by_path = {}

    def leave_out(self, window: ShellWindow) -> None:
        self._closed_paths.add(window.path)
        if self._windows is not None:
            self._windows = [
                other for other in self._windows if other.path != window.path
            ]

    def open_windows(self) -> list[ShellWindow]:
        if self._windows is None:
            self._windows = open_windows()
        return self._windows

    def has_rivals(
        self, window: ShellWindow, dirty: DirtyPath, working_tree: str
    ) -> bool:
        return self._claims_on(dirty, working_tree).include_a_rival_of(window)

    def may_settle(
        self, window: ShellWindow, dirty: DirtyPath, working_tree: str
    ) -> bool:
        claims = self._claims_on(dirty, working_tree)
        return claims.let_settle(window, self._closed_paths)

    def _claims_on(self, dirty: DirtyPath, working_tree: str) -> PathClaims:
        if dirty.path not in self._claims_by_path:
            self._claims_by_path[dirty.path] = PathClaims(
                dirty, working_tree, self.open_windows()
            )
        return self._claims_by_path[dirty.path]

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
