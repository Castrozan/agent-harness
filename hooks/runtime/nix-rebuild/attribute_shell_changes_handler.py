from __future__ import annotations

from ended_commands import has_written_its_exit, settle_ended_commands
from hook_dispatch import HandlerResult
from shell_change_settlement import settle_changes_left_to
from shell_command_windows import (
    ShellWindow,
    background_task_id,
    close_window,
    keep_window_in_background,
    open_windows,
    outlived_its_foreground_wait,
    window_of,
    with_dirty_before,
)
from working_trees_now import WorkingTreesNow


def handle(hook_input: dict) -> HandlerResult | None:
    window = window_of(hook_input)
    session_id = hook_input.get("session_id", "")
    now = WorkingTreesNow()
    notices = [
        _settle(window, hook_input, now) if window else "",
        _settle_finished(session_id, now),
    ]
    notice = " ".join(filter(None, notices))
    return HandlerResult(additional_context=notice) if notice else None


def _settle(window: ShellWindow, hook_input: dict, now: WorkingTreesNow) -> str:
    task_id = background_task_id(hook_input)
    if task_id or outlived_its_foreground_wait(window, hook_input):
        keep_window_in_background(window, task_id)
        return ""
    window = with_dirty_before(window)
    close_window(window)
    return settle_changes_left_to(window, now)


def _settle_finished(session_id: str, now: WorkingTreesNow) -> str:
    own_windows = open_windows(session_id) if session_id else []
    return settle_ended_commands(list(filter(has_written_its_exit, own_windows)), now)
