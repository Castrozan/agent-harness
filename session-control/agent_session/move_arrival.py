from __future__ import annotations

import json
import time
from collections.abc import Sequence

from .move_place import MoveFailed, Place
from .rex_program_rest import WORKING_PROGRAM_STATES, root_program_state

UNATTENDED_REX_SESSION = "clawde"
ARRIVAL_DEADLINE_SECONDS = 120
ARRIVAL_POLL_SECONDS = 1
IDLE_POLLS_BEFORE_ENTER = 3


def _rex(place: Place, *arguments: str) -> dict:
    try:
        output = place.run('exec rex --autostart=false "$@"', *arguments)
    except MoveFailed as failure:
        raise MoveFailed(f"Rex on {place.host or 'this machine'}: {failure}") from failure
    return json.loads(output) if output.strip() else {}


def _tabs(place: Place, rex_session: str) -> dict[str, str]:
    view = _rex(place, "session", "inspect", rex_session, "--json")
    return {
        window["window_id"]: window["focused_block_id"]
        for window in view.get("windows", [])
    }


def rex_session_on(place: Place, preferred_label: str) -> str:
    sessions = _rex(place, "session", "list", "--json").get("sessions", [])
    attended = [
        session for session in sessions if session["label"] != UNATTENDED_REX_SESSION
    ]
    for session in attended:
        if session["label"] == preferred_label:
            return session["session_id"]
    if not attended:
        raise MoveFailed(f"Rex on {place.host or 'this machine'} has no session to open a tab in")
    return attended[0]["session_id"]


def open_tab(
    place: Place,
    rex_session: str,
    label: str,
    directory: str,
    command: list[str],
    environment: Sequence[str] = (),
) -> str:
    present = _tabs(place, rex_session)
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
        *(word for entry in environment for word in ("--env", entry)),
        "--json",
        "--",
        *command,
    ]
    try:
        return _rex(place, *arguments)["block_ids"][0]
    except MoveFailed:
        opened = [
            block
            for window, block in _tabs(place, rex_session).items()
            if window not in present
        ]
        if len(opened) != 1:
            raise
        return opened[0]


def close_tab(place: Place, block_identifier: str) -> None:
    _rex(place, "block", "close", "-s", block_identifier, block_identifier)


def _block_call(place: Place, block_identifier: str, method: str) -> dict:
    return _rex(
        place, "block", "call", "-s", block_identifier, "-b", block_identifier, method
    )


def _holds_an_unsent_prompt(records: list[dict]) -> bool:
    return any(
        record.get("app") == "opencode" and record.get("state") == "idle"
        for record in records
    )


def _press_enter(place: Place, block_identifier: str) -> None:
    _rex(place, "send-key", "-s", block_identifier, "-b", block_identifier, "enter")


def wait_until_it_works(place: Place, block_identifier: str) -> None:
    machine = place.host or "this machine"
    deadline = time.monotonic() + ARRIVAL_DEADLINE_SECONDS
    last_failure = ""
    idle_polls = 0
    while time.monotonic() < deadline:
        try:
            status = _block_call(place, block_identifier, "program_status")
            last_exit = _block_call(place, block_identifier, "process").get("last_exit")
        except MoveFailed as failure:
            last_failure = f": {failure}"
        else:
            last_failure = ""
            records = status.get("records") or []
            state = root_program_state(records)
            if state in WORKING_PROGRAM_STATES:
                return
            if last_exit:
                raise MoveFailed(
                    f"the session ended as it opened on {machine}, "
                    f"with status {last_exit.get('exit_code')}"
                )
            if _holds_an_unsent_prompt(records):
                idle_polls += 1
                if idle_polls % IDLE_POLLS_BEFORE_ENTER == 0:
                    _press_enter(place, block_identifier)
        time.sleep(ARRIVAL_POLL_SECONDS)
    raise MoveFailed(
        f"the session did not start working on {machine} "
        f"within {ARRIVAL_DEADLINE_SECONDS} seconds{last_failure}"
    )


def withdraw(place: Place, block_identifier: str, failure: MoveFailed) -> MoveFailed:
    try:
        close_tab(place, block_identifier)
    except MoveFailed as unclosed:
        return MoveFailed(
            f"{failure}. Its tab {block_identifier} on {place.host or 'this machine'} could not be closed and "
            f"may hold a second copy of this session: {unclosed}"
        )
    return failure
