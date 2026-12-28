from __future__ import annotations

import json
import sys

from datetime import datetime, timezone

from due_replays import DueReplay, take_settled_replays, take_surface_replays
from finished_commits import has_waiting_commits
from replay_settings import setting_number
from session_quiet import stayed_idle_for

WAKE_EXIT_CODE = 2
SECONDS_WITHOUT_READABLE_SETTINGS = (0, 60 * 60)


def _report_of(due: DueReplay) -> str:
    import subprocess

    completed = subprocess.run(
        ["replay", "--reader", "claude", *due.arguments],
        cwd=due.repository,
        capture_output=True,
        text=True,
    )
    return "" if completed.returncode == 0 else completed.stdout + completed.stderr


def _wake_with_reports(due_replays: list[DueReplay]) -> None:
    reports = [_report_of(due) for due in due_replays]
    unexplained = "\n".join(report for report in reports if report)
    if unexplained:
        print(unexplained, file=sys.stderr)
        sys.exit(WAKE_EXIT_CODE)


def _waits() -> tuple[int, int]:
    try:
        return (
            setting_number("quiet-minutes") * 60,
            setting_number("abandoned-minutes") * 60,
        )
    except ValueError:
        return SECONDS_WITHOUT_READABLE_SETTINGS


def main() -> None:
    hook_input = json.load(sys.stdin)
    stopped_at = datetime.now(timezone.utc)
    session_id = hook_input.get("session_id", "")
    _wake_with_reports(take_surface_replays(session_id))
    if not has_waiting_commits(session_id):
        return
    transcript = hook_input.get("transcript_path", "")
    quiet_seconds, abandoned_seconds = _waits()
    if stayed_idle_for(quiet_seconds, transcript, stopped_at):
        _wake_with_reports(take_settled_replays(hook_input, abandoned_seconds))


if __name__ == "__main__":
    main()
