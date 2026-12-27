from __future__ import annotations

import os

_CODEX_SHELL_TOOL_NAME = "shell"
_CODEX_WRITE_TOOL_NAME = "apply_patch"
_APPLY_PATCH_COMMAND_NAMES = ("apply_patch", "applypatch")
_SHELL_INTERPRETER_NAMES = ("bash", "sh", "zsh", "dash", "ksh")

CLAUDE_TOOL_NAMES_BY_CODEX_TOOL_NAME = {_CODEX_WRITE_TOOL_NAME: ("Edit", "Write")}
CLAUDE_TOOL_NAMES_BY_GROK_TOOL_NAME = {
    "run_terminal_command": ("Bash",),
    "bash": ("Bash",),
    "Shell": ("Bash",),
    "search_replace": ("Edit",),
    "hashline_edit": ("Edit",),
    "StrReplace": ("Edit",),
    "write": ("Write",),
    "read_file": ("Read",),
    "web_fetch": ("WebFetch",),
    "Fetch": ("WebFetch",),
    "spawn_subagent": ("Agent",),
    "task": ("Agent",),
}
_GROK_FILE_PATH_ALIAS = {"file_path": "path"}
_GROK_INPUT_ALIASES_BY_TOOL_NAME = {
    "search_replace": _GROK_FILE_PATH_ALIAS,
    "hashline_edit": _GROK_FILE_PATH_ALIAS,
    "StrReplace": _GROK_FILE_PATH_ALIAS,
    "read_file": _GROK_FILE_PATH_ALIAS,
    "write": {**_GROK_FILE_PATH_ALIAS, "content": "contents"},
}


def matchable_tool_names(tool_name: str):
    return (
        (tool_name or "",)
        + CLAUDE_TOOL_NAMES_BY_CODEX_TOOL_NAME.get(tool_name, ())
        + CLAUDE_TOOL_NAMES_BY_GROK_TOOL_NAME.get(tool_name, ())
    )


def _runs_a_shell_command(tool_name) -> bool:
    return "Bash" in CLAUDE_TOOL_NAMES_BY_GROK_TOOL_NAME.get(tool_name, ())


def _normalized_grok_shell_payload(hook_input: dict) -> dict:
    tool_input = hook_input.get("tool_input")
    if isinstance(tool_input, dict) and tool_input.get("block_until_ms") == 0:
        tool_input = {**tool_input, "run_in_background": True}
    return {**hook_input, "tool_name": "Bash", "tool_input": tool_input}


def normalize_grok_tool_payload(hook_input: dict) -> dict:
    if not isinstance(hook_input, dict):
        return hook_input
    if _runs_a_shell_command(hook_input.get("tool_name")):
        return _normalized_grok_shell_payload(hook_input)
    tool_input = hook_input.get("tool_input")
    if not isinstance(tool_input, dict):
        return hook_input
    canonical_inputs = _canonical_grok_inputs(hook_input.get("tool_name"), tool_input)
    if not canonical_inputs:
        return hook_input
    return {**hook_input, "tool_input": {**tool_input, **canonical_inputs}}


def _canonical_grok_inputs(tool_name, tool_input: dict) -> dict:
    aliases = _GROK_INPUT_ALIASES_BY_TOOL_NAME.get(tool_name, {})
    return {
        canonical_name: tool_input[alias]
        for canonical_name, alias in aliases.items()
        if canonical_name not in tool_input and alias in tool_input
    }


def script_argument_of_shell_interpreter_invocation(command_argument_vector):
    if len(command_argument_vector) < 3:
        return None
    interpreter_name = os.path.basename(str(command_argument_vector[0]))
    if interpreter_name not in _SHELL_INTERPRETER_NAMES:
        return None
    return _script_argument_after_option(command_argument_vector)


def _script_argument_after_option(command_argument_vector):
    for flag_index in range(1, len(command_argument_vector) - 1):
        flag = str(command_argument_vector[flag_index])
        if flag.startswith("-") and "c" in flag.lstrip("-"):
            return str(command_argument_vector[flag_index + 1])
    return None


def normalize_codex_tool_payload(hook_input: dict) -> dict:
    if not isinstance(hook_input, dict):
        return hook_input
    if hook_input.get("tool_name") != _CODEX_SHELL_TOOL_NAME:
        return hook_input
    return _normalize_shell_tool_payload(hook_input)


def _normalize_shell_tool_payload(hook_input: dict) -> dict:
    tool_input = hook_input.get("tool_input")
    if not isinstance(tool_input, dict):
        return hook_input

    command_argument_vector = tool_input.get("command")
    if not isinstance(command_argument_vector, list) or not command_argument_vector:
        return hook_input
    if str(command_argument_vector[0]) in _APPLY_PATCH_COMMAND_NAMES:
        return {**hook_input, "tool_name": _CODEX_WRITE_TOOL_NAME}

    import shlex

    normalized_hook_input = dict(hook_input)
    normalized_tool_input = dict(tool_input)
    interpreted_script = script_argument_of_shell_interpreter_invocation(
        command_argument_vector
    )
    normalized_tool_input["command"] = _normalized_shell_command(
        command_argument_vector, interpreted_script, shlex
    )
    normalized_hook_input["tool_name"] = "Bash"
    normalized_hook_input["tool_input"] = normalized_tool_input
    return normalized_hook_input


def _normalized_shell_command(command_argument_vector, interpreted_script, shlex):
    if interpreted_script is not None:
        return interpreted_script
    return shlex.join(str(command_part) for command_part in command_argument_vector)
