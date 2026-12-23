from __future__ import annotations

import os

from hook_state_directory import hook_state_directory

UNIDENTIFIED_SESSION = "unknown-session"


def temporary_directory() -> str:
    return hook_state_directory()


def session_ledger_path(ledger_name: str, session_id: str) -> str:
    return os.path.join(
        temporary_directory(),
        f"claude-{ledger_name}-ledger-{session_id or UNIDENTIFIED_SESSION}.txt",
    )


def append_path_to_session_ledger(
    ledger_name: str, session_id: str, file_path: str
) -> None:
    try:
        with open(session_ledger_path(ledger_name, session_id), "a") as ledger_file:
            ledger_file.write(file_path + "\n")
    except OSError:
        pass


def read_session_ledger(ledger_name: str, session_id: str) -> list[str]:
    try:
        with open(session_ledger_path(ledger_name, session_id)) as ledger_file:
            return list(
                dict.fromkeys(line.strip() for line in ledger_file if line.strip())
            )
    except OSError:
        return []


def clear_session_ledger(ledger_name: str, session_id: str) -> None:
    try:
        os.remove(session_ledger_path(ledger_name, session_id))
    except OSError:
        pass


def read_and_clear_session_ledger(ledger_name: str, session_id: str) -> list[str]:
    recorded_paths = read_session_ledger(ledger_name, session_id)
    clear_session_ledger(ledger_name, session_id)
    return recorded_paths
