import json
import os
import subprocess
import time
from pathlib import Path

COMMAND = Path(__file__).resolve().parents[1] / "agent-session"
PREFLIGHT_COMMAND = (
    Path(__file__).resolve().parents[1] / "agent-session-restart-preflight.py"
)
COMPACT_WHEN_IDLE_COMMAND = (
    Path(__file__).resolve().parents[1] / "agent-session-compact-when-idle"
)
REX_PANE_COMMAND = Path(__file__).resolve().parents[1] / "agent-session-rex-pane.py"
DETACHED_LAUNCHER_COMMAND = (
    Path(__file__).resolve().parents[2]
    / "harnesses"
    / "claude-code"
    / "scripts"
    / "launch-command-detached-into-new-session"
)
CONTINUATION_PROMPT = "This session was restarted. Continue from where you left off."
SESSION_IDENTIFIER = "01a08137-f15e-7680-8ff1-5b4fe898b515"
TURN_END_WAIT_CALL = "agent wait w1:p2 --until idle --until done --timeout 3600000"
DEFERRED_CALLS_DEADLINE_SECONDS = 10
HERDR_STUB = """#!/bin/sh
printf '%s\\n' "$*" >> "$HERDR_CALLS"
if [ "${1:-} ${2:-}" = 'agent get' ]; then
  printf '%s\\n' "$HERDR_AGENT_RESPONSE"
  exit 0
fi
if [ "${1:-} ${2:-}" = 'agent wait' ]; then
  exit "${HERDR_WAIT_EXIT_STATUS:-0}"
fi
if [ "${1:-} ${2:-} ${5:-}" = 'agent prompt --wait' ]; then
  exit "${HERDR_PROMPT_WAIT_EXIT_STATUS:-0}"
fi
printf '%s\\n' "$@"
"""
REX_STUB = """#!/bin/sh
shift
printf '%s\\n' "$*" >> "$REX_CALLS"
case "$1 $2 ${5:-}" in
"block call process") printf '%s\\n' "$REX_PROCESS_RESPONSE" ;;
"block call program_status") printf '%s\\n' "$REX_PROGRAM_STATUS_RESPONSE" ;;
"block call program_resume_records") printf '%s\\n' "$REX_RESUME_RECORDS_RESPONSE" ;;
esac
case "$1" in
events) printf '%s\\n' "$REX_EVENTS" ;;
session) printf '%s\\n' "$REX_SESSION_VIEW_RESPONSE" ;;
split) printf '%s\\n' '{"block_ids":["block:replacement"]}' ;;
esac
"""


def saved_rollout(codex_home, session_identifier=SESSION_IDENTIFIER):
    rollout_directory = codex_home / "sessions" / "2026" / "09" / "09"
    rollout_directory.mkdir(parents=True)
    rollout_path = (
        rollout_directory / f"rollout-2026-09-09T00-00-00-{session_identifier}.jsonl"
    )
    rollout_path.write_text(
        json.dumps(
            {
                "type": "session_meta",
                "payload": {"id": session_identifier},
            }
        )
        + "\n",
        encoding="utf-8",
    )


def agent_response(agent_name="codex", session_identifier=SESSION_IDENTIFIER):
    return json.dumps(
        {
            "result": {
                "agent": {
                    "agent": agent_name,
                    "agent_session": {
                        "agent": agent_name,
                        "kind": "id",
                        "source": f"herdr:{agent_name}",
                        "value": session_identifier,
                    },
                }
            }
        }
    )


def _install_command(tmp_path, name, script):
    command = tmp_path / name
    command.write_text(script, encoding="utf-8")
    command.chmod(0o755)


def run_command(tmp_path, arguments, environment=None, persist_session=True):
    _install_command(tmp_path, "herdr", HERDR_STUB)
    _install_command(tmp_path, "rex", REX_STUB)
    for name, launcher in (
        ("agent-session-restart-preflight", f"python3 {PREFLIGHT_COMMAND}"),
        ("agent-session-compact-when-idle", f"bash {COMPACT_WHEN_IDLE_COMMAND}"),
        (
            "launch-command-detached-into-new-session",
            f"python3 {DETACHED_LAUNCHER_COMMAND}",
        ),
        ("agent-session-rex-pane", f"python3 {REX_PANE_COMMAND}"),
    ):
        _install_command(tmp_path, name, f'#!/bin/sh\nexec {launcher} "$@"\n')
    codex_home = tmp_path / "codex-home"
    if persist_session:
        saved_rollout(codex_home)
    command_environment = os.environ.copy()
    command_environment.pop("CLAWDE_AGENT_NAME", None)
    command_environment.pop("REX_BLOCK", None)
    command_environment.update(
        {
            "CODEX_HOME": str(codex_home),
            "CODEX_THREAD_ID": SESSION_IDENTIFIER,
            "HERDR_AGENT_RESPONSE": agent_response(),
            "HERDR_CALLS": str(tmp_path / "herdr-calls"),
            "HERDR_PANE_ID": "w1:p2",
            "REX_CALLS": str(tmp_path / "rex-calls"),
            "PATH": f"{tmp_path}:{command_environment['PATH']}",
        }
    )
    command_environment.update(environment or {})
    return subprocess.run(
        ["bash", str(COMMAND), *arguments],
        capture_output=True,
        text=True,
        check=False,
        env=command_environment,
    )


def pane_manager_calls(tmp_path):
    calls = []
    for calls_path in (tmp_path / "herdr-calls", tmp_path / "rex-calls"):
        if calls_path.exists():
            calls += calls_path.read_text(encoding="utf-8").splitlines()
    return calls


def deferred_pane_manager_calls(tmp_path, expected_call_count):
    deadline = time.monotonic() + DEFERRED_CALLS_DEADLINE_SECONDS
    calls = pane_manager_calls(tmp_path)
    while len(calls) < expected_call_count and time.monotonic() < deadline:
        time.sleep(0.05)
        calls = pane_manager_calls(tmp_path)
    return calls
