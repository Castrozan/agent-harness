from __future__ import annotations

import glob
import os
import re
import tempfile

from shell_change_settlement import settle_changes_left_to
from shell_command_windows import ShellWindow, close_window, with_dirty_before
from working_trees_now import WorkingTreesNow

EXIT_LINE = re.compile(rb"\n\[(?:exited with code \d+|killed)\]\s*\Z")
LONGEST_EXIT_LINE_BYTES = 64


def settle_ended_commands(windows: list[ShellWindow], now: WorkingTreesNow) -> str:
    notices = []
    for window in map(with_dirty_before, windows):
        if close_window(window):
            now.leave_out(window)
            notices.append(settle_changes_left_to(window, now))
    return " ".join(filter(None, notices))


def has_written_its_exit(window: ShellWindow) -> bool:
    if not window.task_id:
        return False
    return any(map(_ends_with_an_exit, _output_paths(window)))


def _output_paths(window: ShellWindow) -> list[str]:
    session_id = glob.escape(window.session_id)
    task_id = glob.escape(window.task_id)
    return [
        path
        for root in {"/tmp", tempfile.gettempdir()}
        for path in glob.glob(
            f"{root}/claude-{os.getuid()}/*/{session_id}/tasks/{task_id}.output"
        )
    ]


def _ends_with_an_exit(path: str) -> bool:
    try:
        with open(path, "rb") as output:
            size = output.seek(0, os.SEEK_END)
            output.seek(max(0, size - LONGEST_EXIT_LINE_BYTES))
            return bool(EXIT_LINE.search(b"\n" + output.read()))
    except OSError:
        return False
