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
    try:
        completed = subprocess.run(
            ["rex", "--autostart=false", "--timeout=30s", "-S", host, *arguments],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            check=False,
            timeout=REX_TIMEOUT_SECONDS,
        )
    except subprocess.TimeoutExpired as timeout:
        raise MoveFailed(f"Rex on {host} did not answer") from timeout
    if completed.returncode != 0:
        raise MoveFailed(f"Rex on {host}: {completed.stderr.strip()}")
    return json.loads(completed.stdout) if completed.stdout.strip() else {}


def _tabs(host: str, rex_session: str) -> dict[str, str]:
    view = _rex(host, "session", "inspect", rex_session, "--json")
    return {
        window["window_id"]: window["focused_block_id"]
        for window in view.get("windows", [])
    }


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
    present = _tabs(host, rex_session)
    arguments = [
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
    ]
    try:
        return _rex(host, *arguments)["block_ids"][0]
    except MoveFailed:
        opened = [
            block
            for window, block in _tabs(host, rex_session).items()
            if window not in present
        ]
        if len(opened) != 1:
            raise
        return opened[0]


def close_tab(host: str, block_identifier: str) -> None:
    _rex(host, "block", "close", block_identifier)


def wait_until_it_works(host: str, block_identifier: str) -> None:
    deadline = time.monotonic() + ARRIVAL_DEADLINE_SECONDS
    last_failure = ""
    while time.monotonic() < deadline:
        try:
            status = _rex(
                host, "block", "call", "-b", block_identifier, "program_status"
            )
        except MoveFailed as failure:
            last_failure = f": {failure}"
        else:
            last_failure = ""
            state = root_program_state(status.get("records") or [])
            if state in WORKING_PROGRAM_STATES:
                return
        time.sleep(ARRIVAL_POLL_SECONDS)
    raise MoveFailed(
        f"the session did not start working on {host} "
        f"within {ARRIVAL_DEADLINE_SECONDS} seconds{last_failure}"
    )


def withdraw(host: str, block_identifier: str, failure: MoveFailed) -> MoveFailed:
    try:
        close_tab(host, block_identifier)
    except MoveFailed as unclosed:
        return MoveFailed(
            f"{failure}. Its tab {block_identifier} on {host} could not be closed and "
            f"may hold a second copy of this session: {unclosed}"
        )
    return failure
