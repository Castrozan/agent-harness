from __future__ import annotations

import os

from hook_state_directory import hook_state_directory


def report_path(session_id: str) -> str:
    return os.path.join(hook_state_directory(), f"replay-report-{session_id}.txt")


def take_report(session_id: str) -> str:
    path = report_path(session_id)
    try:
        with open(path) as report_file:
            report = report_file.read()
        os.remove(path)
    except OSError:
        return ""
    return report.strip()
