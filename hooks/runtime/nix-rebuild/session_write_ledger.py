from __future__ import annotations

import os

from session_scoped_path_ledger import (
    append_path_to_session_ledger,
    clear_session_ledger,
    read_session_ledger,
    session_ledger_path,
)

SESSION_WRITE_LEDGER_NAME = "session-write"
WAITING_LEDGER_NAME = "waiting-for-the-stop"


def session_has_recorded_writes(session_id: str) -> bool:
    return os.path.exists(session_ledger_path(SESSION_WRITE_LEDGER_NAME, session_id))


def append_session_write(session_id: str, file_path: str) -> None:
    append_path_to_session_ledger(SESSION_WRITE_LEDGER_NAME, session_id, file_path)


def recorded_session_writes(session_id: str) -> list[str]:
    return read_session_ledger(SESSION_WRITE_LEDGER_NAME, session_id)


def let_wait_for_the_stop(session_id: str, paths: list[str]) -> None:
    for path in paths:
        append_path_to_session_ledger(WAITING_LEDGER_NAME, session_id, path)


def paths_waiting_for_the_stop(session_id: str) -> list[str]:
    return read_session_ledger(WAITING_LEDGER_NAME, session_id)


def forget_session_writes(session_id: str) -> None:
    clear_session_ledger(SESSION_WRITE_LEDGER_NAME, session_id)
    clear_session_ledger(WAITING_LEDGER_NAME, session_id)
