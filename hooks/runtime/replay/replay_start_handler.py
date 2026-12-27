from __future__ import annotations

from changed_surfaces import keep_uncommitted_writes, take_changed_surfaces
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
    changed_surfaces = take_changed_surfaces(session_id)
    if not changed_surfaces:
        return
    import subprocess

    from hook_dispatch import requested_hook_surface

    for changed in changed_surfaces:
        keep_uncommitted_writes(session_id, changed)
        subprocess.Popen(
            ["sh", "-c", REPLAY_INTO_REPORT, "replay", report_path(session_id)]
            + ["--reader", requested_hook_surface(), *changed.names],
            cwd=changed.repository,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
