from __future__ import annotations

from due_replays import take_due_replays
from replay_report import report_path

REPLAY_INTO_REPORT = """
report=$1
shift
replay "$@" >"$report.running.$$" 2>&1 || cat "$report.running.$$" >>"$report"
rm -f "$report.running.$$"
"""


def handle(hook_input: dict) -> None:
    if hook_input.get("hook_event_name") == "SubagentStop":
        return
    session_id = hook_input.get("session_id", "")
    due_replays = take_due_replays(session_id)
    if not due_replays:
        return
    import subprocess

    from hook_dispatch import requested_hook_surface

    for due in due_replays:
        subprocess.Popen(
            ["sh", "-c", REPLAY_INTO_REPORT, "replay", report_path(session_id)]
            + ["--reader", requested_hook_surface(), *due.arguments],
            cwd=due.repository,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
