from __future__ import annotations

import json
import os
import subprocess
import sys
import time

from . import rex_block
from .codex_command_line import codex_session_identifier_from_command_words
from .effort import command_at_effort, continuation_prompt
from .processes import process_lineage
from .rex_pane_presentation import present_as, presentation_in_active_window
from .rex_program_rest import root_program_state
from .rex_resume_command import (
    restorable_resume_record,
    resume_command_opening_with,
)

CODEX_PROGRAM_NAME = "codex"
CONTINUATION_PROMPT = "This session was restarted. Continue from where you left off."
PREVIOUS_AGENT_EXIT_DEADLINE_SECONDS = 30
PREVIOUS_AGENT_EXIT_POLL_SECONDS = 0.1
PYTHON_ISOLATION_FLAGS = ("-E", "-s", "-B")
CODEX_PREFLIGHT_TIMEOUT_SECONDS = 60
ORPHANING_SHELL_SCRIPT = '"$@" </dev/null >/dev/null 2>&1 &'
ORPHANING_SHELL_TIMEOUT_SECONDS = 10


class PaneOperationRefused(Exception):
    pass


def _own_command_line(*arguments: str) -> list[str]:
    return [
        sys.executable,
        *PYTHON_ISOLATION_FLAGS,
        os.path.abspath(sys.argv[0]),
        *arguments,
    ]


def _launch_orphaned(command_line: list[str]) -> None:
    subprocess.run(
        ["sh", "-c", ORPHANING_SHELL_SCRIPT, "sh", *command_line],
        check=True,
        start_new_session=True,
        timeout=ORPHANING_SHELL_TIMEOUT_SECONDS,
    )


def _enclosing_block_process(block_identifier: str, caller_lineage: set[int]) -> dict:
    block_process = rex_block.block_process(block_identifier)
    block_child = block_process.get("child")
    block_child_identifier = (
        block_child.get("pid") if isinstance(block_child, dict) else None
    )
    if block_child_identifier not in caller_lineage:
        raise PaneOperationRefused(
            f"REX_BLOCK names {block_identifier}, which does not enclose this "
            "process; the pane was left untouched."
        )
    return block_process


def _resume_record(block_identifier: str, caller_lineage: set[int]) -> dict:
    resume_record = restorable_resume_record(
        rex_block.program_resume_records(block_identifier), caller_lineage
    )
    if resume_record is None:
        raise PaneOperationRefused(
            "Rex holds no trusted resume command for the agent in this pane; the "
            "running process was left untouched."
        )
    return resume_record


def _continuing_resume_command(
    resume_record: dict, prompt: str = CONTINUATION_PROMPT
) -> list[str]:
    resume_command = resume_command_opening_with(resume_record, prompt)
    if resume_command is None:
        raise PaneOperationRefused(
            f"agent-session cannot open {resume_record.get('program')} with the "
            "continuation prompt; the running process was left untouched."
        )
    return resume_command


def _preflight_codex_session(resume_record: dict) -> None:
    if resume_record.get("program") != CODEX_PROGRAM_NAME:
        return
    session_identifier = codex_session_identifier_from_command_words(
        [str(word) for word in resume_record["command"]]
    )
    if not session_identifier:
        raise PaneOperationRefused(
            "Codex session restart refused: Rex has no resumable Codex session "
            "for this pane."
        )
    preflight = subprocess.run(
        ["agent-session-restart-preflight", "--rex-codex-session", session_identifier],
        check=False,
        timeout=CODEX_PREFLIGHT_TIMEOUT_SECONDS,
    )
    if preflight.returncode != 0:
        raise SystemExit(preflight.returncode)


def print_target(block_identifier: str) -> None:
    block_process = _enclosing_block_process(
        block_identifier, process_lineage(os.getpid())
    )
    print(json.dumps({"block": block_identifier, "process": block_process}))


def exit_pane(block_identifier: str) -> None:
    _enclosing_block_process(block_identifier, process_lineage(os.getpid()))
    rex_block.close_block(block_identifier)


def compact(block_identifier: str) -> None:
    _enclosing_block_process(block_identifier, process_lineage(os.getpid()))
    status_records = rex_block.program_status_records(block_identifier)
    if root_program_state(status_records) is None:
        raise PaneOperationRefused(
            "The program in this Rex pane reports no status, so the end of its "
            "turn cannot be detected; nothing was queued."
        )
    _launch_orphaned(
        _own_command_line("compact-when-resting-then-continue", block_identifier)
    )
    print(
        "Compaction is queued: it starts when this turn ends, then a new turn "
        "continues the work."
    )


def _restart(
    block_identifier: str, level: str | None, run_after_exit_command: list[str]
) -> None:
    caller_lineage = process_lineage(os.getpid())
    _enclosing_block_process(block_identifier, caller_lineage)
    resume_record = _resume_record(block_identifier, caller_lineage)
    if level is None:
        resume_command = _continuing_resume_command(resume_record)
    else:
        resume_command = _continuing_resume_command(
            {
                **resume_record,
                "command": command_at_effort(
                    resume_record.get("program"), resume_record["command"], level
                ),
            },
            continuation_prompt(level),
        )
    _preflight_codex_session(resume_record)
    replace_agent(
        block_identifier, resume_record, resume_command, run_after_exit_command
    )


def enclosing_resume_record(block_identifier: str) -> dict:
    caller_lineage = process_lineage(os.getpid())
    _enclosing_block_process(block_identifier, caller_lineage)
    resume_record = _resume_record(block_identifier, caller_lineage)
    _preflight_codex_session(resume_record)
    return resume_record


def replace_agent(
    block_identifier: str,
    resume_record: dict,
    command: list[str],
    run_after_exit_command: list[str],
) -> None:
    presentation = presentation_in_active_window(block_identifier)
    environment_entries = resume_record.get("env")
    replacement_block_identifier = rex_block.split_block_running(
        block_identifier,
        resume_record.get("cwd"),
        environment_entries if isinstance(environment_entries, list) else [],
        [
            *run_after_exit_command,
            str(resume_record["owner"]["pid"]),
            "--",
            *command,
        ],
    )
    try:
        present_as(presentation, replacement_block_identifier)
        rex_block.close_block(block_identifier)
    except (rex_block.RexCommandFailed, OSError, subprocess.SubprocessError):
        rex_block.close_block(replacement_block_identifier)
        raise


def restart(block_identifier: str) -> None:
    _restart(block_identifier, None, _own_command_line("run-after-exit"))


def restart_at_effort(
    block_identifier: str, level: str, run_after_exit_command: list[str]
) -> None:
    _restart(block_identifier, level, run_after_exit_command)


def _process_is_running(process_identifier: int) -> bool:
    try:
        os.kill(process_identifier, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def run_after_exit(previous_process_identifier: int, command: list[str]) -> None:
    deadline = time.monotonic() + PREVIOUS_AGENT_EXIT_DEADLINE_SECONDS
    while _process_is_running(previous_process_identifier):
        if time.monotonic() >= deadline:
            raise PaneOperationRefused(
                f"The previous agent process {previous_process_identifier} is "
                "still running, so its session was not resumed here."
            )
        time.sleep(PREVIOUS_AGENT_EXIT_POLL_SECONDS)
    os.execvp(command[0], command)


ENCLOSING_PANE_OPERATIONS = {
    "print-target": print_target,
    "exit": exit_pane,
    "compact": compact,
    "restart": restart,
}
