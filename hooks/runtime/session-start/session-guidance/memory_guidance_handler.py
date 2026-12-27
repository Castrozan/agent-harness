#!/usr/bin/env python3

from __future__ import annotations

from hook_dispatch import HandlerResult
from session_context_command_runner import run_cmd
from session_context_concurrent_gathering import start_gathering

GUIDANCE_COMMAND = ["memory-system", "guidance"]
GUIDANCE_TIMEOUT_SECONDS = 2


def guidance_result(finished_command):
    exit_code, guidance = finished_command
    if exit_code != 0 or not guidance:
        return None
    return HandlerResult(additional_context=guidance)


def handle(hook_input: dict):
    finish_gathering = start_gathering(
        {
            "guidance": lambda: run_cmd(
                GUIDANCE_COMMAND, timeout=GUIDANCE_TIMEOUT_SECONDS
            )
        }
    )
    return lambda: guidance_result(finish_gathering()["guidance"])
