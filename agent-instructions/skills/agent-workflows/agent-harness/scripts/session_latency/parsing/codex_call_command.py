import json
import re
from dataclasses import dataclass
from typing import Any

SHELL_TOOL_NAME = "shell"
SHELL_LAUNCHER_ARGUMENTS = ["bash", "-lc"]
COMMAND_ARGUMENT_PATTERN = re.compile(
    r'cmd\s*:\s*("(?:[^"\\]|\\.)*"|`(?:[^`\\]|\\.)*`|\'(?:[^\'\\]|\\.)*\')'
)


@dataclass(frozen=True)
class CallInvocation:
    name: str | None
    command: str | None


def resolve_invocation(payload: dict[str, Any]) -> CallInvocation:
    name = payload.get("name")
    command = command_from_arguments(payload.get("input") or payload.get("arguments"))
    if command is None:
        return CallInvocation(name=name, command=None)
    return CallInvocation(name=SHELL_TOOL_NAME, command=command)


def command_from_arguments(raw_arguments: Any) -> str | None:
    if not isinstance(raw_arguments, str):
        return None
    match = COMMAND_ARGUMENT_PATTERN.search(raw_arguments)
    if match:
        return decode_quoted_command(match.group(1))
    return command_from_json_arguments(raw_arguments)


def decode_quoted_command(quoted_literal: str) -> str:
    unquoted = quoted_literal[1:-1]
    if quoted_literal[0] != '"':
        return unquoted
    try:
        return json.loads(quoted_literal)
    except json.JSONDecodeError:
        return unquoted


def command_from_json_arguments(raw_arguments: str) -> str | None:
    arguments = parse_json_object(raw_arguments)
    return command_from_candidate(arguments.get("cmd") or arguments.get("command"))


def parse_json_object(raw_arguments: str) -> dict[str, Any]:
    try:
        arguments = json.loads(raw_arguments)
    except json.JSONDecodeError:
        return {}
    return arguments if isinstance(arguments, dict) else {}


def command_from_candidate(candidate: Any) -> str | None:
    if isinstance(candidate, str):
        return candidate or None
    if isinstance(candidate, list) and is_command_parts(candidate):
        return " ".join(without_shell_launcher(candidate))
    return None


def is_command_parts(candidate: list[Any]) -> bool:
    return bool(candidate) and all(isinstance(part, str) for part in candidate)


def without_shell_launcher(command_parts: list[str]) -> list[str]:
    if command_parts[:2] == SHELL_LAUNCHER_ARGUMENTS:
        return command_parts[2:]
    return command_parts
