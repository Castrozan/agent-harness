from __future__ import annotations

import json
import subprocess
import time

from .move_place import MoveFailed
from .rex_program_rest import WORKING_PROGRAM_STATES, root_program_state

UNATTENDED_REX_SESSION = "clawde"
ARRIVAL_DEADLINE_SECONDS = 120
ARRIVAL_POLL_SECONDS = 1
REX_TIMEOUT_SECONDS = 40


def _rex(host: str, *arguments: str) -> dict:
    completed = subprocess.run(
        ["rex", "--autostart=false", "--timeout=30s", "-S", host, *arguments],
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        check=False,
        timeout=REX_TIMEOUT_SECONDS,
    )
    if completed.returncode != 0:
        raise MoveFailed(f"Rex on {host}: {completed.stderr.strip()}")
    return json.loads(completed.stdout) if completed.stdout.strip() else {}


def rex_session_on(host: str, preferred_label: str) -> str:
    sessions = _rex(host, "session", "list", "--json").get("sessions", [])
    attended = [
        session for session in sessions if session["label"] != UNATTENDED_REX_SESSION
    ]
    for session in attended:
        if session["label"] == preferred_label:
            return session["session_id"]
    if not attended:
        raise MoveFailed(f"Rex on {host} has no session to open a tab in")
    return attended[0]["session_id"]


def open_tab(
    host: str, rex_session: str, label: str, directory: str, command: list[str]
) -> str:
    created = _rex(
        host,
        "window",
        "new",
        "-s",
        rex_session,
        label,
        "--focus=false",
        "--cwd",
        directory,
        "--interactive",
        "--json",
        "--",
        *command,
    )
    return created["block_ids"][0]


def close_tab(host: str, block_identifier: str) -> None:
    _rex(host, "block", "close", block_identifier)


def wait_until_it_works(host: str, block_identifier: str) -> None:
    deadline = time.monotonic() + ARRIVAL_DEADLINE_SECONDS
    while time.monotonic() < deadline:
        status = _rex(host, "block", "call", "-b", block_identifier, "program_status")
        if root_program_state(status.get("records") or []) in WORKING_PROGRAM_STATES:
            return
        time.sleep(ARRIVAL_POLL_SECONDS)
    raise MoveFailed(
        f"the session did not start working on {host} "
        f"within {ARRIVAL_DEADLINE_SECONDS} seconds"
    )
