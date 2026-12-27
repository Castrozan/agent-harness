#!/usr/bin/env python3

from __future__ import annotations

import os
import shutil
from pathlib import Path

from hook_dispatch import HandlerResult
from session_context_command_runner import run_cmd

GUIDANCE_COMMAND = ["agent-api", "directives", "--guidance"]
GUIDANCE_TIMEOUT_SECONDS = 2
LOCAL_EXECUTION_BOUND = (
    "Run a command here instead when it should finish within a minute or reads "
    "files that exist only on this machine: a job receives none of them and "
    "costs several model turns."
)


def installed_program_identity():
    program_path = os.path.realpath(shutil.which(GUIDANCE_COMMAND[0]) or "")
    if not program_path.startswith("/nix/store/"):
        return None
    state_home = os.environ.get("XDG_STATE_HOME") or os.path.expanduser(
        "~/.local/state"
    )
    try:
        chosen_targets = os.stat(
            os.path.join(state_home, "agent-api", "directives.json")
        ).st_mtime_ns
    except FileNotFoundError:
        chosen_targets = 0
    return f"{program_path} {chosen_targets}"


def remembered_guidance_path():
    cache_home = os.environ.get("XDG_CACHE_HOME") or os.path.expanduser("~/.cache")
    return Path(cache_home) / "claude-code-hooks" / "compute-placement-guidance"


def remembered_guidance(program_identity):
    try:
        remembered_identity, _, guidance = (
            remembered_guidance_path().read_text().partition("\n")
        )
    except OSError:
        return None
    return guidance if remembered_identity == program_identity else None


def remember_guidance(program_identity, guidance):
    guidance_path = remembered_guidance_path()
    temporary_path = guidance_path.with_suffix(f".{os.getpid()}")
    try:
        guidance_path.parent.mkdir(parents=True, exist_ok=True)
        temporary_path.write_text(f"{program_identity}\n{guidance}")
        temporary_path.replace(guidance_path)
    except OSError:
        return


def current_guidance():
    program_identity = installed_program_identity()
    if program_identity:
        guidance = remembered_guidance(program_identity)
        if guidance is not None:
            return guidance
    exit_code, guidance = run_cmd(GUIDANCE_COMMAND, timeout=GUIDANCE_TIMEOUT_SECONDS)
    if exit_code != 0:
        return ""
    if program_identity:
        remember_guidance(program_identity, guidance)
    return guidance


def handle(hook_input: dict):
    guidance = current_guidance()
    if not guidance:
        return None
    return HandlerResult(additional_context=f"{guidance} {LOCAL_EXECUTION_BOUND}")
