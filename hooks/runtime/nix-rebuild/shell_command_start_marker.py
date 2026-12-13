from __future__ import annotations

import os

from session_scoped_path_ledger import session_ledger_path

SHELL_COMMAND_START_MARKER_NAME = "dotfiles-shell-start"


def mark_shell_command_started(session_id: str) -> None:
    try:
        with open(_marker_path(session_id), "w"):
            pass
    except OSError:
        pass


def shell_command_start_nanoseconds(session_id: str) -> int | None:
    try:
        return os.stat(_marker_path(session_id)).st_mtime_ns
    except OSError:
        return None


def _marker_path(session_id: str) -> str:
    return session_ledger_path(SHELL_COMMAND_START_MARKER_NAME, session_id)
