from __future__ import annotations

import json
import sys

from datetime import datetime, timezone

from due_replays import DueReplay, take_settled_replays, take_surface_replays
from finished_commits import has_waiting_commits
from session_quiet import stayed_idle_for

WAKE_EXIT_CODE = 2
SETTLED_AFTER_SECONDS = 10 * 60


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


def main() -> None:
    hook_input = json.load(sys.stdin)
    stopped_at = datetime.now(timezone.utc)
    session_id = hook_input.get("session_id", "")
    _wake_with_reports(take_surface_replays(session_id))
    if not has_waiting_commits(session_id):
        return
    transcript = hook_input.get("transcript_path", "")
    if stayed_idle_for(SETTLED_AFTER_SECONDS, transcript, stopped_at):
        _wake_with_reports(take_settled_replays(hook_input))


if __name__ == "__main__":
    main()
