from __future__ import annotations

import os

SESSION_COMMAND = "dotfiles-session"
CARD_TIMEOUT_SECONDS = 8.0


def session_state_directory(session_identifier: str) -> str:
    state_home = os.environ.get("XDG_STATE_HOME") or os.path.expanduser(
        "~/.local/state"
    )
    return os.path.join(
        state_home, "dotfiles", "supervised-session", session_identifier
    )


def is_safe_session_identifier(session_identifier: str) -> bool:
    letters = session_identifier.replace("-", "").replace("_", "")
    return session_identifier.isascii() and letters.isalnum()


def has_supervised_session(session_identifier: str) -> bool:
    return is_safe_session_identifier(session_identifier or "") and os.path.isdir(
        session_state_directory(session_identifier)
    )


def session_card(session_identifier: str, card_arguments: tuple = ()) -> str:
    if not has_supervised_session(session_identifier):
        return ""
    import shutil
    import subprocess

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
