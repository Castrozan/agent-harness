from __future__ import annotations

import re

from codex_tool_payload import matchable_tool_names
from hook_dispatch import HandlerResult

COMMAND_ARGUMENT_NAMES = ("command", "cmd")
COMMAND_JUDGING_TOOL_MATCHER = "Bash|Monitor"
TOOLS_THAT_IGNORE_A_COMMAND = ("Agent", "grep")


def _reaches_the_command_guards(tool_name: str) -> bool:
    return any(
        re.fullmatch(COMMAND_JUDGING_TOOL_MATCHER, matchable_name)
        for matchable_name in matchable_tool_names(tool_name)
    )


def _carries_a_command(tool_input) -> bool:
    return isinstance(tool_input, dict) and any(
        tool_input.get(argument_name) for argument_name in COMMAND_ARGUMENT_NAMES
    )


def handle(hook_input):
    tool_name = hook_input.get("tool_name", "")
    if not _carries_a_command(hook_input.get("tool_input")):
        return None
    if tool_name in TOOLS_THAT_IGNORE_A_COMMAND:
        return None
    if _reaches_the_command_guards(tool_name):
        return None
    return HandlerResult(
        decision="deny",
        reason=(
            f"Contract broken: the tool {tool_name!r} carries a command that no command guard reads, so it would run "
            "unjudged. Map the tool to Bash in hooks/runtime/common/codex_tool_payload.py, or name it in "
            "unjudged_command_contract_handler.py if it runs nothing."
        ),
    )
