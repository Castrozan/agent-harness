from __future__ import annotations

import os

from session_scoped_path_ledger import (
    append_path_to_session_ledger,
    clear_session_ledger,
    read_session_ledger,
    session_ledger_path,
)
from unreplayed_writes import remember_unreplayed_write

DOTFILES_WRITE_LEDGER_NAME = "dotfiles-write"


def session_has_recorded_dotfiles_writes(session_id: str) -> bool:
    return os.path.exists(session_ledger_path(DOTFILES_WRITE_LEDGER_NAME, session_id))


def append_dotfiles_write(session_id: str, file_path: str) -> None:
    append_path_to_session_ledger(DOTFILES_WRITE_LEDGER_NAME, session_id, file_path)
    remember_unreplayed_write(session_id, file_path)


def recorded_dotfiles_writes(session_id: str) -> list[str]:
    return read_session_ledger(DOTFILES_WRITE_LEDGER_NAME, session_id)


def forget_dotfiles_writes(session_id: str) -> None:
    clear_session_ledger(DOTFILES_WRITE_LEDGER_NAME, session_id)
