from __future__ import annotations

import os
import re

from hook_dispatch import HandlerResult

DOTFILES_COPY_PATH_PATTERN = r"(?:^|[\s/])castrozan/\.?dotfiles(?:/|$)"
DOTFILES_COPY_REASON = "castrozan/.dotfiles must not live on disk; write outside it."


def _patch_text(tool_input) -> str:
    if isinstance(tool_input, str):
        return tool_input
    return tool_input.get("patch_text") or ""


def _written_path(tool_name: str, tool_input) -> str:
    if tool_name == "apply_patch":
        return _patch_text(tool_input)
    if tool_name not in ("Write", "Edit", "NotebookEdit"):
        return ""
    return tool_input.get("notebook_path") or tool_input.get("file_path") or ""


def _judged_command(hook_input):
    from command_law import start_judging
    from destructive_command_permission import session_may_destroy

    command = (hook_input.get("tool_input") or {}).get("command") or ""
    if not command:
        return None
    broken_law = start_judging(
        command, hook_input.get("cwd") or os.getcwd(), session_may_destroy()
    )
    return lambda: _denial("Bash", broken_law())


def _refusal_of_written_path(tool_name: str, tool_input) -> str:
    written_path = _written_path(tool_name, tool_input or {})
    if re.search(DOTFILES_COPY_PATH_PATTERN, written_path, re.IGNORECASE):
        return DOTFILES_COPY_REASON
    return ""


def _denial(tool_name, refusal):
    if not refusal:
        return None
    message = f"BLOCKED ({tool_name}): {refusal}"
    return HandlerResult(decision="deny", reason=message, system_message=message)


def handle(hook_input):
    tool_name = hook_input.get("tool_name", "")
    if tool_name == "Bash":
        return _judged_command(hook_input)
    return _denial(
        tool_name, _refusal_of_written_path(tool_name, hook_input.get("tool_input"))
    )
