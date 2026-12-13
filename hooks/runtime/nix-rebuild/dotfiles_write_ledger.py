from __future__ import annotations

import os

from session_scoped_path_ledger import (
    append_path_to_session_ledger,
    read_and_clear_session_ledger,
    session_ledger_path,
)

DOTFILES_WRITE_LEDGER_NAME = "dotfiles-write"
EVERY_SESSION = "*"


def session_has_recorded_dotfiles_writes(session_id: str) -> bool:
    return os.path.exists(session_ledger_path(DOTFILES_WRITE_LEDGER_NAME, session_id))


def append_dotfiles_write(session_id: str, file_path: str) -> None:
    append_path_to_session_ledger(DOTFILES_WRITE_LEDGER_NAME, session_id, file_path)


def read_and_clear_dotfiles_writes(session_id: str) -> list[str]:
    return read_and_clear_session_ledger(DOTFILES_WRITE_LEDGER_NAME, session_id)


def recorded_dotfiles_writes(session_id: str) -> list[str]:
    return _paths_listed_in(session_ledger_path(DOTFILES_WRITE_LEDGER_NAME, session_id))


def dotfiles_writes_recorded_by_other_sessions(session_id: str) -> set[str]:
    own_ledger_path = session_ledger_path(DOTFILES_WRITE_LEDGER_NAME, session_id)
    ledger_directory = os.path.dirname(own_ledger_path)
    ledger_name_prefix = os.path.basename(
        session_ledger_path(DOTFILES_WRITE_LEDGER_NAME, EVERY_SESSION)
    ).split(EVERY_SESSION)[0]
    return {
        recorded_path
        for ledger_name in os.listdir(ledger_directory)
        if ledger_name.startswith(ledger_name_prefix)
        and os.path.join(ledger_directory, ledger_name) != own_ledger_path
        for recorded_path in _paths_listed_in(
            os.path.join(ledger_directory, ledger_name)
        )
    }


def _paths_listed_in(ledger_path: str) -> list[str]:
    try:
        with open(ledger_path) as ledger_file:
            return [line.strip() for line in ledger_file if line.strip()]
    except OSError:
        return []
