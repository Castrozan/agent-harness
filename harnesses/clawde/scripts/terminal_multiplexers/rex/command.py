import json
import subprocess


def run_rex_command(arguments: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["rex", "--autostart=false", *arguments],
        capture_output=True,
        text=True,
        check=False,
    )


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


def list_rex_session_ids() -> list[str]:
    result = run_rex_command(["ls", "--json"])
    if result.returncode != 0:
        return []
    try:
        sessions = json.loads(result.stdout).get("sessions") or []
    except (json.JSONDecodeError, AttributeError):
        return []
    return [session["session_id"] for session in sessions if session.get("session_id")]
