from __future__ import annotations

import json
import sys

from changed_surfaces import (
    ChangedSurfaces,
    keep_uncommitted_writes,
    take_changed_surfaces,
)

WAKE_EXIT_CODE = 2


def _report_of(changed: ChangedSurfaces) -> str:
    import subprocess

    completed = subprocess.run(
        ["replay", "--reader", "claude", *changed.names],
        cwd=changed.repository,
        capture_output=True,
        text=True,
    )
    return "" if completed.returncode == 0 else completed.stdout + completed.stderr


def main() -> None:
    session_id = json.load(sys.stdin).get("session_id", "")
    reports = []
    for changed in take_changed_surfaces(session_id):
        keep_uncommitted_writes(session_id, changed)
        reports.append(_report_of(changed))
    unexplained = "\n".join(report for report in reports if report)
    if unexplained:
        print(unexplained, file=sys.stderr)
        sys.exit(WAKE_EXIT_CODE)


if __name__ == "__main__":
    main()
