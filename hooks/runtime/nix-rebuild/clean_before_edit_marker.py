from __future__ import annotations

import hashlib
import os

from session_scoped_path_ledger import session_ledger_path

CLEAN_BEFORE_EDIT_LEDGER_NAME = "clean-before-edit"


def remember_clean_before_edit(session_id: str, path: str) -> None:
    with open(_marker_path(session_id, path), "w"):
        pass


def forget_clean_before_edit(session_id: str, path: str) -> bool:
    try:
        os.remove(_marker_path(session_id, path))
    except FileNotFoundError:
        return False
    return True


def _marker_path(session_id: str, path: str) -> str:
    path_digest = hashlib.sha256(os.path.realpath(path).encode()).hexdigest()
    return session_ledger_path(
        f"{CLEAN_BEFORE_EDIT_LEDGER_NAME}-{path_digest[:16]}", session_id
    )
