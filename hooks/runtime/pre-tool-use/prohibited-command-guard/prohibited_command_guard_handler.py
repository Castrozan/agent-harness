from __future__ import annotations

import os
import re
import sys

_MODULE_DIRECTORY = os.path.dirname(os.path.realpath(__file__))
_ANCESTOR_DIRECTORY = _MODULE_DIRECTORY
_SHARED_MODULE_CANDIDATE_DIRECTORIES = [_MODULE_DIRECTORY]
while _ANCESTOR_DIRECTORY != os.path.dirname(_ANCESTOR_DIRECTORY):
    _ANCESTOR_DIRECTORY = os.path.dirname(_ANCESTOR_DIRECTORY)
    _SHARED_MODULE_CANDIDATE_DIRECTORIES.append(
        os.path.join(_ANCESTOR_DIRECTORY, "common")
    )
for _shared_module_candidate_directory in _SHARED_MODULE_CANDIDATE_DIRECTORIES:
    if (
        os.path.isdir(_shared_module_candidate_directory)
        and _shared_module_candidate_directory not in sys.path
    ):
        sys.path.insert(0, _shared_module_candidate_directory)

from hook_dispatch import HandlerResult  # noqa: E402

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


def _refusal_of_command(hook_input) -> str:
    from command_law import broken_law
    from destructive_command_permission import session_may_destroy

    command = (hook_input.get("tool_input") or {}).get("command") or ""
    if not command:
        return ""
    return broken_law(
        command, hook_input.get("cwd") or os.getcwd(), session_may_destroy()
    )


def _refusal_of_written_path(tool_name: str, tool_input) -> str:
    written_path = _written_path(tool_name, tool_input or {})
    if re.search(DOTFILES_COPY_PATH_PATTERN, written_path, re.IGNORECASE):
        return DOTFILES_COPY_REASON
    return ""


def handle(hook_input):
    tool_name = hook_input.get("tool_name", "")
    if tool_name == "Bash":
        refusal = _refusal_of_command(hook_input)
    else:
        refusal = _refusal_of_written_path(tool_name, hook_input.get("tool_input"))
    if not refusal:
        return None
    message = f"BLOCKED ({tool_name}): {refusal}"
    return HandlerResult(decision="deny", reason=message, system_message=message)
