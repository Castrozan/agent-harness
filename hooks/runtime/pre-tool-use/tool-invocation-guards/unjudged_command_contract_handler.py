from __future__ import annotations

from hook_dispatch import HandlerResult

COMMAND_ARGUMENT_NAMES = ("command", "cmd")
TOOLS_WHOSE_COMMAND_IS_JUDGED = ("Bash", "Monitor")
TOOLS_THAT_IGNORE_A_COMMAND = ("Agent", "apply_patch", "grep")


def _carries_a_command(tool_input) -> bool:
    return isinstance(tool_input, dict) and any(
        tool_input.get(argument_name) for argument_name in COMMAND_ARGUMENT_NAMES
    )


def handle(hook_input):
    tool_name = hook_input.get("tool_name", "")
    if not _carries_a_command(hook_input.get("tool_input")):
        return None
    if tool_name in TOOLS_WHOSE_COMMAND_IS_JUDGED + TOOLS_THAT_IGNORE_A_COMMAND:
        return None
    return HandlerResult(
        decision="deny",
        reason=(
            f"Contract broken: the tool {tool_name!r} carries a command that no command guard reads, so it would run "
            "unjudged. Map the tool to Bash in hooks/runtime/common/codex_tool_payload.py, or name it in "
            "unjudged_command_contract_handler.py if it runs nothing."
        ),
    )
