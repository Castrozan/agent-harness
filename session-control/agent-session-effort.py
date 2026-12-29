#!/usr/bin/env python3

from __future__ import annotations

import os
import shutil
import subprocess
import sys

from agent_session import effort, herdr_pane, rex_pane
from agent_session.rex_block import RexCommandFailed

RUN_AFTER_EXIT_PROGRAM = "agent-session-rex-pane"
USAGE = "usage: agent-session effort [LEVEL]"


def _restart_at_effort(program: str, process_identifier: int, level: str) -> None:
    run_after_exit_program = shutil.which(RUN_AFTER_EXIT_PROGRAM)
    if run_after_exit_program is None:
        raise effort.EffortUnavailable(f"{RUN_AFTER_EXIT_PROGRAM} is not installed.")
    run_after_exit_command = [run_after_exit_program, "run-after-exit"]
    rex_block_identifier = os.environ.get("REX_BLOCK", "")
    herdr_pane_identifier = os.environ.get("HERDR_PANE_ID", "")
    if herdr_pane_identifier:
        herdr_pane.restart_at_effort(
            herdr_pane_identifier,
            program,
            process_identifier,
            level,
            run_after_exit_command,
        )
    elif rex_block_identifier:
        rex_pane.restart_at_effort(rex_block_identifier, level, run_after_exit_command)
    else:
        raise effort.EffortUnavailable("No enclosing Herdr or Rex pane was found.")


def _dispatch(arguments: list[str]) -> int:
    if len(arguments) > 1:
        print(USAGE, file=sys.stderr)
        return 2
    program, process_identifier = effort.enclosing_harness()
    if not arguments:
        print(effort.current_effort(program))
        return 0
    level = arguments[0]
    if program == "opencode":
        print(f"Effort is now {effort.switch_opencode_effort(level)}, from the next model call.")
        return 0
    effort.require_level(level, effort.RESTARTED_HARNESS_LEVELS[program], program)
    if effort.current_effort(program) == level:
        print(f"This session already runs at effort {level}.")
        return 0
    _restart_at_effort(program, process_identifier, level)
    return 0


def main() -> int:
    try:
        return _dispatch(sys.argv[1:])
    except (
        effort.EffortUnavailable,
        rex_pane.PaneOperationRefused,
        RexCommandFailed,
        OSError,
        subprocess.SubprocessError,
    ) as failure:
        print(failure, file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
