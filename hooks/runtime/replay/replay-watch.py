from __future__ import annotations

import json
import sys

from due_replays import DueReplay, take_due_replays

WAKE_EXIT_CODE = 2


def _report_of(due: DueReplay) -> str:
    import subprocess

    completed = subprocess.run(
        ["replay", "--reader", "claude", *due.arguments],
        cwd=due.repository,
        capture_output=True,
        text=True,
    )
    return "" if completed.returncode == 0 else completed.stdout + completed.stderr


def main() -> None:
    hook_input = json.load(sys.stdin)
    session_id = hook_input.get("session_id", "")
    transcript = hook_input.get("transcript_path", "")
    reports = []
    for due in take_due_replays(session_id, transcript):
        reports.append(_report_of(due))
    unexplained = "\n".join(report for report in reports if report)
    if unexplained:
        print(unexplained, file=sys.stderr)
        sys.exit(WAKE_EXIT_CODE)


if __name__ == "__main__":
    main()
