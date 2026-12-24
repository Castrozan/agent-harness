#!/usr/bin/env python3

from __future__ import annotations

import os
import subprocess
import sys

from agent_session import rex_compaction, rex_pane
from agent_session.rex_block import RexCommandFailed

USAGE = "usage: agent-session-rex-pane print-target | exit | compact | restart"


def _run_enclosing_pane_operation(operation: str) -> int:
    block_identifier = os.environ.get("REX_BLOCK", "")
    if not block_identifier:
        print("No enclosing Rex pane was found.", file=sys.stderr)
        return 1
    rex_pane.ENCLOSING_PANE_OPERATIONS[operation](block_identifier)
    return 0


def _dispatch(arguments: list[str]) -> int:
    match arguments:
        case ["compact-when-resting-then-continue", block_identifier]:
            rex_compaction.compact_when_resting_then_continue(block_identifier)
        case ["run-after-exit", process_identifier, "--", _, *_] if (
            process_identifier.isdigit()
        ):
            rex_pane.run_after_exit(int(process_identifier), arguments[3:])
        case [operation] if operation in rex_pane.ENCLOSING_PANE_OPERATIONS:
            return _run_enclosing_pane_operation(operation)
        case _:
            print(USAGE, file=sys.stderr)
            return 2
    return 0


def main() -> int:
    try:
        return _dispatch(sys.argv[1:])
    except (
        rex_pane.PaneOperationRefused,
        RexCommandFailed,
        subprocess.SubprocessError,
    ) as failure:
        print(failure, file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
