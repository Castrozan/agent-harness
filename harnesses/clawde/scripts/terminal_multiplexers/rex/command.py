import json
import subprocess
from pathlib import Path

REX_COMMAND_TIMEOUT_SECONDS = 10.0
SESSION_SNAPSHOT_SCRIPT = Path(__file__).with_name("session_snapshot.lua")


def run_rex_command(arguments: list[str]) -> subprocess.CompletedProcess:
    full_arguments = ["rex", "--autostart=false", *arguments]
    try:
        return subprocess.run(
            full_arguments,
            capture_output=True,
            text=True,
            check=False,
            timeout=REX_COMMAND_TIMEOUT_SECONDS,
        )
    except (OSError, subprocess.TimeoutExpired) as failure:
        return subprocess.CompletedProcess(full_arguments, 1, "", str(failure))


def call_rex_api(method: str, session_id: str, arguments: dict) -> dict | None:
    result = run_rex_command(
        ["api", "call", "-s", session_id, method, json.dumps(arguments)]
    )
    if result.returncode != 0:
        return None
    try:
        return json.loads(result.stdout)
    except json.JSONDecodeError:
        return None


def call_block_method(
    session_id: str, block_id: str, method: str, arguments: dict | None = None
) -> dict | None:
    return call_rex_api(
        "block.method",
        session_id,
        {
            "session_id": session_id,
            "block_id": block_id,
            "method": method,
            "args": arguments or {},
        },
    )


def list_rex_session_ids() -> list[str] | None:
    result = run_rex_command(["ls", "--json"])
    if result.returncode != 0:
        return None
    try:
        sessions = json.loads(result.stdout).get("sessions") or []
    except (json.JSONDecodeError, AttributeError):
        return None
    return [session["session_id"] for session in sessions if session.get("session_id")]


def read_session_snapshot(session_id: str) -> list[dict] | None:
    result = run_rex_command(["do", "-s", session_id, str(SESSION_SNAPSHOT_SCRIPT)])
    if result.returncode != 0:
        return None
    try:
        return list(json.loads(result.stdout).get("blocks") or [])
    except (json.JSONDecodeError, AttributeError):
        return None
