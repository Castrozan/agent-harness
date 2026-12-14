from __future__ import annotations

import os

from session_scoped_path_ledger import (
    append_path_to_session_ledger,
    read_and_clear_session_ledger,
    session_ledger_path,
)

DOTFILES_WRITE_LEDGER_NAME = "dotfiles-write"


def session_has_recorded_dotfiles_writes(session_id: str) -> bool:
    return os.path.exists(session_ledger_path(DOTFILES_WRITE_LEDGER_NAME, session_id))


def append_dotfiles_write(session_id: str, file_path: str) -> None:
    append_path_to_session_ledger(DOTFILES_WRITE_LEDGER_NAME, session_id, file_path)


def read_and_clear_dotfiles_writes(session_id: str) -> list[str]:
    return read_and_clear_session_ledger(DOTFILES_WRITE_LEDGER_NAME, session_id)


def recorded_dotfiles_writes(session_id: str) -> list[str]:
    try:
        with open(
            session_ledger_path(DOTFILES_WRITE_LEDGER_NAME, session_id)
        ) as ledger_file:
            return [line.strip() for line in ledger_file if line.strip()]
    except OSError:
        return []
