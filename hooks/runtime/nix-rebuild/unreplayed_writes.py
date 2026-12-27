from __future__ import annotations

from session_scoped_path_ledger import (
    append_path_to_session_ledger,
    read_and_clear_session_ledger,
)

UNREPLAYED_LEDGER_NAME = "unreplayed-write"


def remember_unreplayed_write(session_id: str, path: str) -> None:
    append_path_to_session_ledger(UNREPLAYED_LEDGER_NAME, session_id, path)


def take_unreplayed_writes(session_id: str) -> list[str]:
    return read_and_clear_session_ledger(UNREPLAYED_LEDGER_NAME, session_id)
