from __future__ import annotations

from enum import Enum

from . import rex_block


class PanePresentation(Enum):
    UNATTENDED = "unattended"
    FOCUSED = "focused"
    ZOOMED = "zoomed"


def _window_focused_on(session_view: dict, block_identifier: str) -> dict | None:
    windows = session_view.get("windows")
    for window in windows if isinstance(windows, list) else []:
        if (
            isinstance(window, dict)
            and window.get("focused_block_id") == block_identifier
        ):
            return window
    return None


def presentation_in_active_window(block_identifier: str) -> PanePresentation:
    session_view = rex_block.session_view(block_identifier)
    window = _window_focused_on(session_view, block_identifier)
    if window is None:
        return PanePresentation.UNATTENDED
    if window.get("window_id") != session_view.get("active_window_id"):
        return PanePresentation.UNATTENDED
    if window.get("zoomed_block_id") == block_identifier:
        return PanePresentation.ZOOMED
    return PanePresentation.FOCUSED


def present_as(presentation: PanePresentation, block_identifier: str) -> None:
    if presentation is PanePresentation.ZOOMED:
        rex_block.zoom_block(block_identifier)
    if presentation is PanePresentation.FOCUSED:
        rex_block.focus_block(block_identifier)
