from __future__ import annotations

from hook_dispatch import HandlerResult
from session_scoped_path_ledger import (
    append_path_to_session_ledger,
    clear_session_ledger,
    read_session_ledger,
)
from shell_command_windows import close_window, open_windows, with_dirty_before
from uncommitted_session_work import uncommitted_work_of

ASKED_LEDGER_NAME = "uncommitted-at-stop"


def handle(hook_input: dict) -> HandlerResult | None:
    if hook_input.get("hook_event_name") == "SubagentStop":
        return None
    session_id = hook_input.get("session_id", "")
    _settle_ended_commands(session_id, hook_input)
    uncommitted_entries = uncommitted_work_of(session_id)
    if not hook_input.get("stop_hook_active"):
        clear_session_ledger(ASKED_LEDGER_NAME, session_id)
    already_asked = read_session_ledger(ASKED_LEDGER_NAME, session_id)
    if set(uncommitted_entries) <= set(already_asked):
        return None
    for entry in uncommitted_entries:
        append_path_to_session_ledger(ASKED_LEDGER_NAME, session_id, entry)
    from uncommitted_write_notice import notice_to_commit_before_stopping

    return notice_to_commit_before_stopping(uncommitted_entries)


def _settle_ended_commands(session_id: str, hook_input: dict) -> None:
    windows = [window for window in open_windows() if window.session_id == session_id]
    if not windows:
        return
    from shell_change_settlement import settle_changes_left_to
    from working_trees_now import WorkingTreesNow

    now = WorkingTreesNow()
    running_task_ids = {
        task.get("id")
        for task in hook_input.get("background_tasks") or []
        if task.get("status") == "running"
    }
    a_subagent_may_run = bool(running_task_ids - {window.task_id for window in windows})
    for window in windows:
        if window.in_background:
            still_runs = window.task_id in running_task_ids
        else:
            still_runs = a_subagent_may_run
        if still_runs:
            continue
        window = with_dirty_before(window)
        if window.task_id or not window.in_background:
            close_window(window)
            now.leave_out(window)
        settle_changes_left_to(window, now)
