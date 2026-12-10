import json
import os
import subprocess
import sys
import time

from . import rex_block
from .harness import codex_session_identifier_from_command_words
from .processes import process_lineage
from .rex_pane_presentation import present_as, presentation_in_active_window
from .rex_program_rest import root_program_state, wait_until_program_rests

CODEX_PROGRAM_NAME = "codex"
COMPACT_COMMAND = "/compact"
CONTINUATION_PROMPT = "This session was restarted. Continue from where you left off."
PROGRAM_REST_DEADLINE_SECONDS = 3600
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


def _is_owned_by(resume_record: dict, caller_lineage: set[int]) -> bool:
    owner = resume_record.get("owner")
    return isinstance(owner, dict) and owner.get("pid") in caller_lineage


def _is_restorable(resume_record: dict) -> bool:
    if not resume_record.get("chosen") or not resume_record.get("trusted"):
        return False
    command = resume_record.get("command")
    return isinstance(command, list) and bool(command)


def _resume_record(block_identifier: str, caller_lineage: set[int]) -> dict:
    for resume_record in rex_block.program_resume_records(block_identifier):
        if _is_owned_by(resume_record, caller_lineage) and _is_restorable(
            resume_record
        ):
            return resume_record
    raise PaneOperationRefused(
        "Rex holds no trusted resume command for the agent in this pane; the "
        "running process was left untouched."
    )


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
        _own_command_line("submit-when-resting", block_identifier, COMPACT_COMMAND)
    )
    print("Compaction is queued and starts when this turn ends.")


def restart(block_identifier: str) -> None:
    caller_lineage = process_lineage(os.getpid())
    _enclosing_block_process(block_identifier, caller_lineage)
    resume_record = _resume_record(block_identifier, caller_lineage)
    _preflight_codex_session(resume_record)
    presentation = presentation_in_active_window(block_identifier)
    environment_entries = resume_record.get("env")
    replacement_block_identifier = rex_block.split_block_running(
        block_identifier,
        resume_record.get("cwd"),
        environment_entries if isinstance(environment_entries, list) else [],
        _own_command_line(
            "run-after-exit",
            str(resume_record["owner"]["pid"]),
            "--",
            *[str(word) for word in resume_record["command"]],
        ),
    )
    try:
        _launch_orphaned(
            _own_command_line(
                "submit-when-resting",
                replacement_block_identifier,
                CONTINUATION_PROMPT,
            )
        )
        present_as(presentation, replacement_block_identifier)
        rex_block.close_block(block_identifier)
    except (rex_block.RexCommandFailed, OSError, subprocess.SubprocessError):
        rex_block.close_block(replacement_block_identifier)
        raise


def submit_when_resting(block_identifier: str, text: str) -> None:
    if wait_until_program_rests(block_identifier, PROGRAM_REST_DEADLINE_SECONDS):
        rex_block.submit_text(block_identifier, text)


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
