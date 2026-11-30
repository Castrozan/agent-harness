from __future__ import annotations

import os
import re
import shutil
import subprocess
from pathlib import Path

SESSION_COMMAND = "dotfiles-session"
CARD_TIMEOUT_SECONDS = 8.0
SAFE_SESSION_IDENTIFIER = re.compile(r"[A-Za-z0-9_-]+")


def session_state_directory(session_identifier: str) -> Path:
    state_home = os.environ.get("XDG_STATE_HOME") or str(
        Path.home() / ".local" / "state"
    )
    return Path(state_home) / "dotfiles" / "supervised-session" / session_identifier


def has_supervised_session(session_identifier: str) -> bool:
    return (
        SAFE_SESSION_IDENTIFIER.fullmatch(session_identifier or "") is not None
        and session_state_directory(session_identifier).is_dir()
    )


def session_card(session_identifier: str, card_arguments: tuple = ()) -> str:
    if not has_supervised_session(session_identifier):
        return ""
    session_command = shutil.which(SESSION_COMMAND)
    if session_command is None:
        return ""
    try:
        completed = subprocess.run(
            [session_command, "--session", session_identifier, "card", *card_arguments],
            capture_output=True,
            text=True,
            check=False,
            timeout=CARD_TIMEOUT_SECONDS,
        )
    except (OSError, subprocess.TimeoutExpired):
        return ""
    return completed.stdout.strip() if completed.returncode == 0 else ""
