from __future__ import annotations

from hook_dispatch import HandlerResult
from shell_command_windows import (
    ShellWindow,
    background_task_id,
    close_window,
    keep_window_in_background,
    outlived_its_foreground_wait,
    window_of,
)


def handle(hook_input: dict) -> HandlerResult | None:
    window = window_of(hook_input)
    if window is None:
        return None
    from shell_change_attribution import record_changes_made_by

    try:
        changed_paths = record_changes_made_by(window.session_id, hook_input)
    finally:
        _settle_window(window, hook_input)
    owed_now = [path for path in changed_paths if not _is_submodule_pin(path)]
    if not owed_now:
        return None
    from uncommitted_write_notice import notice_of_shell_changes

    return HandlerResult(additional_context=notice_of_shell_changes(owed_now))


def _is_submodule_pin(path: str) -> bool:
    from uncommitted_write_status import is_submodule_pin

    return is_submodule_pin(path)


def _settle_window(window: ShellWindow, hook_input: dict) -> None:
    task_id = background_task_id(hook_input)
    if task_id or outlived_its_foreground_wait(window, hook_input):
        keep_window_in_background(window, task_id)
    else:
        close_window(window)
