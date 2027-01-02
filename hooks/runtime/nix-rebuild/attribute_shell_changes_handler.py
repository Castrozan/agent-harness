from __future__ import annotations

from hook_dispatch import HandlerResult
from shell_command_windows import (
    background_task_id,
    close_window,
    keep_window_in_background,
    outlived_its_foreground_wait,
    window_of,
    with_dirty_before,
)


def handle(hook_input: dict) -> HandlerResult | None:
    window = window_of(hook_input)
    if window is None:
        return None
    task_id = background_task_id(hook_input)
    if task_id or outlived_its_foreground_wait(window, hook_input):
        keep_window_in_background(window, task_id)
        return None
    from shell_change_settlement import settle_changes_left_to
    from working_trees_now import WorkingTreesNow

    window = with_dirty_before(window)
    close_window(window)
    notice = settle_changes_left_to(window, WorkingTreesNow())
    return HandlerResult(additional_context=notice) if notice else None
