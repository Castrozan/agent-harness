from __future__ import annotations

from session_scoped_path_ledger import (
    append_path_to_session_ledger,
    read_and_clear_session_ledger,
)

DOTFILES_WRITE_LEDGER_NAME = "dotfiles-write"


def append_dotfiles_write(session_id: str, file_path: str) -> None:
    append_path_to_session_ledger(DOTFILES_WRITE_LEDGER_NAME, session_id, file_path)


def read_and_clear_dotfiles_writes(session_id: str) -> list[str]:
    return read_and_clear_session_ledger(DOTFILES_WRITE_LEDGER_NAME, session_id)
