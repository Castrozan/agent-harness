from __future__ import annotations

import json
import shlex
import subprocess

from .effort import EffortUnavailable, command_at_effort, continuation_prompt
from .rex_resume_command import OPENING_PROMPT_WORDS_BY_PROGRAM

HERDR_TIMEOUT_SECONDS = 30
RESUME_WORDS_BY_PROGRAM = {
    "claude": ("claude", "--resume"),
    "codex": ("codex", "resume"),
    "pi": ("pi", "--session"),
}


def _herdr(*arguments: str) -> str:
    completed = subprocess.run(
        ["herdr", *arguments],
        capture_output=True,
        text=True,
        check=False,
        timeout=HERDR_TIMEOUT_SECONDS,
    )
    if completed.returncode != 0:
        raise EffortUnavailable(
            completed.stderr.strip() or completed.stdout.strip() or f"herdr {arguments[0]} failed"
        )
    return completed.stdout


def _pane_identifier(response: str) -> str:
    pending = [json.loads(response)]
    while pending:
        value = pending.pop(0)
        if isinstance(value, dict):
            if value.get("pane_id"):
                return value["pane_id"]
            pending.extend(value.values())
        elif isinstance(value, list):
            pending.extend(value)
    raise EffortUnavailable("Herdr opened no pane for the resumed session.")


def _preflight(agent_response: str) -> None:
    preflight = subprocess.run(
        ["agent-session-restart-preflight"],
        input=agent_response,
        text=True,
        check=False,
        timeout=HERDR_TIMEOUT_SECONDS,
    )
    if preflight.returncode != 0:
        raise EffortUnavailable("The running session was left untouched.")


def restart_at_effort(
    pane_identifier: str,
    program: str,
    process_identifier: int,
    level: str,
    run_after_exit_command: list[str],
) -> None:
    agent_response = _herdr("agent", "get", pane_identifier)
    _preflight(agent_response)
    agent = json.loads(agent_response)["result"]["agent"]
    session = agent.get("agent_session") or {}
    if session.get("agent") != program or session.get("kind") != "id":
        raise EffortUnavailable(f"Herdr has no resumable {program} session for this pane.")
    command = [
        *run_after_exit_command,
        str(process_identifier),
        "--",
        *command_at_effort(
            program, [*RESUME_WORDS_BY_PROGRAM[program], session["value"]], level
        ),
        *OPENING_PROMPT_WORDS_BY_PROGRAM[program],
        continuation_prompt(level),
    ]
    replacement_pane = _pane_identifier(
        _herdr(
            "pane", "split", "--pane", pane_identifier, "--direction", "right",
            "--cwd", agent["cwd"], "--no-focus",
        )
    )
    try:
        _herdr("pane", "run", replacement_pane, shlex.join(command))
        _herdr("agent", "exit")
    except (EffortUnavailable, OSError, subprocess.SubprocessError):
        _herdr("pane", "close", replacement_pane)
        raise
