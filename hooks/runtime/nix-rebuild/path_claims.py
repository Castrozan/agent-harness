from __future__ import annotations

from shell_command_windows import (
    NAMES_ITS_FOLDER,
    POINTS_AT_THE_TREE,
    ShellWindow,
    claim_of,
)
from working_tree_dirt import DirtyPath


class PathClaims:
    def __init__(
        self, dirty: DirtyPath, working_tree: str, windows: list[ShellWindow]
    ):
        self._dirty = dirty
        self._working_tree = working_tree
        self._strongest_by_session: dict[str, int] = {}
        self._blocking = []
        for window in windows:
            if window.opened_at > dirty.changed_at:
                continue
            claim = claim_of(window, dirty.path, working_tree)
            strongest = self._strongest_by_session.get(window.session_id, claim)
            self._strongest_by_session[window.session_id] = max(strongest, claim)
            if not window.in_background or claim >= NAMES_ITS_FOLDER:
                self._blocking.append((claim, window))

    def include_a_rival_of(self, window: ShellWindow) -> bool:
        needed = max(self._claim_of(window), POINTS_AT_THE_TREE)
        return any(
            claim >= needed
            for session_id, claim in self._strongest_by_session.items()
            if session_id != window.session_id
        )

    def let_settle(self, window: ShellWindow, closed_paths: set[str]) -> bool:
        if window.opened_at > self._dirty.changed_at:
            return False
        own_claim = self._claim_of(window)
        return not any(
            claim > own_claim or (claim == own_claim and not other.in_background)
            for claim, other in self._blocking
            if other.path != window.path and other.path not in closed_paths
        )

    def _claim_of(self, window: ShellWindow) -> int:
        return claim_of(window, self._dirty.path, self._working_tree)
