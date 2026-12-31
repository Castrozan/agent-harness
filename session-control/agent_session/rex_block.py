from __future__ import annotations

import json
import subprocess

REX_COMMAND_LINE = ("rex", "--autostart=false")
REX_COMMAND_TIMEOUT_SECONDS = 30
BRACKETED_PASTE_START = "\x1b[200~"
BRACKETED_PASTE_END = "\x1b[201~"


class RexCommandFailed(Exception):
    pass


def _rex_output(arguments: list[str]) -> str:
    try:
        completed = subprocess.run(
            [*REX_COMMAND_LINE, *arguments],
            capture_output=True,
            text=True,
            check=False,
            timeout=REX_COMMAND_TIMEOUT_SECONDS,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        raise RexCommandFailed(f"rex {arguments[0]} failed: {error}") from error
    if completed.returncode != 0:
        raise RexCommandFailed(
            completed.stderr.strip()
            or f"rex {arguments[0]} exited with status {completed.returncode}"
        )
    return completed.stdout


def _rex_json_output(arguments: list[str]) -> dict:
    try:
        response = json.loads(_rex_output(arguments))
    except json.JSONDecodeError as error:
        raise RexCommandFailed(
            f"rex {arguments[0]} returned unreadable data"
        ) from error
    if not isinstance(response, dict):
        raise RexCommandFailed(f"rex {arguments[0]} returned unreadable data")
    return response


def _block_call(block_identifier: str, method: str) -> dict:
    return _rex_json_output(["block", "call", "-s", block_identifier, "-b", block_identifier, method])


def _records(response: dict) -> list[dict]:
    records = response.get("records")
    if not isinstance(records, list):
        return []
    return [record for record in records if isinstance(record, dict)]


def block_process(block_identifier: str) -> dict:
    return _block_call(block_identifier, "process")


def program_status_records(block_identifier: str) -> list[dict]:
    return _records(_block_call(block_identifier, "program_status"))


def program_resume_records(block_identifier: str) -> list[dict]:
    return _records(_block_call(block_identifier, "program_resume_records"))


def session_identifiers() -> list[str]:
    listed = _rex_json_output(["session", "list", "--json"])
    return [session["session_id"] for session in listed.get("sessions", [])]


def blocks_in(window: dict) -> list[str]:
    return [
        block["block_id"]
        for layer in window.get("layers", [])
        for block in layer.get("blocks", [])
    ]


def session_view(block_identifier: str) -> dict:
    return _rex_json_output(["session", "inspect", block_identifier, "--json"])


def focus_block(block_identifier: str) -> None:
    _rex_output(["block", "focus", "-s", block_identifier, block_identifier])


def zoom_block(block_identifier: str) -> None:
    _rex_output(["zoom", "-s", block_identifier, "-b", block_identifier, "--on"])


def close_block(block_identifier: str) -> None:
    _rex_output(["block", "close", block_identifier])


def split_block_running(
    anchor_block_identifier: str,
    working_directory: str | None,
    environment_entries: list[str],
    command: list[str],
) -> str:
    arguments = ["split", "-b", anchor_block_identifier, "--focus=false", "--json"]
    if working_directory:
        arguments += ["--cwd", working_directory]
    for environment_entry in environment_entries:
        arguments += ["--env", environment_entry]
    response = _rex_json_output([*arguments, "--", *command])
    block_identifiers = response.get("block_ids")
    if not isinstance(block_identifiers, list) or not block_identifiers:
        raise RexCommandFailed("rex split returned no block")
    return str(block_identifiers[0])


def submit_text(block_identifier: str, text: str) -> None:
    _rex_output(["send", "-b", block_identifier, text])
    _rex_output(["send-key", "-b", block_identifier, "enter"])


def submit_text_as_paste(block_identifier: str, text: str) -> None:
    submit_text(block_identifier, f"{BRACKETED_PASTE_START}{text}{BRACKETED_PASTE_END}")


def follow_session_events(block_identifier: str) -> subprocess.Popen:
    return subprocess.Popen(
        [*REX_COMMAND_LINE, "events", "-s", block_identifier, "--json"],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        text=True,
    )
