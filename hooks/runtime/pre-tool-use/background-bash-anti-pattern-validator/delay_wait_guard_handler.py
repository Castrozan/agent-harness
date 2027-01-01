from __future__ import annotations

import re

from hook_dispatch import HandlerResult

BASH_TOOL_NAME = "Bash"
MONITOR_TOOL_NAME = "Monitor"
DELAY_COMMAND_MARKERS = (
    "sleep",
    "watch",
    "read -",
    "tail -f",
    "tail -F",
    "tail --follow",
)
LONGEST_BRIEF_DELAY_SECONDS = 5.0
LEADING_SLEEP_PATTERN = re.compile(r"\A\s*sleep\s+[\d.]+[smh]?\s*(?:;|&&|\n)\s*")
EXECUTION_CONTEXT_LABEL_BY_CONTEXT = {
    (BASH_TOOL_NAME, False): "This Bash command",
    (BASH_TOOL_NAME, True): "The backgrounded Bash command",
    (MONITOR_TOOL_NAME, False): "Monitor",
}


def handle(hook_input):
    tool_name = hook_input.get("tool_name")
    if tool_name not in (BASH_TOOL_NAME, MONITOR_TOOL_NAME):
        return None
    tool_input = hook_input.get("tool_input", {})
    command_string = _command_with_a_delay_marker(tool_input)
    if not command_string:
        return None
    runs_in_background = tool_input.get("run_in_background") is True
    execution_context_label = EXECUTION_CONTEXT_LABEL_BY_CONTEXT.get(
        (tool_name, runs_in_background), MONITOR_TOOL_NAME
    )
    return _delay_wait_result(tool_input, command_string, execution_context_label)


def _command_with_a_delay_marker(tool_input):
    command_string = tool_input.get("command", "")
    if not isinstance(command_string, str):
        return ""
    if any(marker in command_string for marker in DELAY_COMMAND_MARKERS):
        return command_string
    return ""


def _without_the_leading_sleep(tool_input, command_string):
    from background_wait_shape_classifier import delay_wait_in

    remaining_command = LEADING_SLEEP_PATTERN.sub("", command_string, count=1)
    if remaining_command == command_string or delay_wait_in(remaining_command):
        return None
    return HandlerResult(
        decision="allow",
        updated_input={**tool_input, "command": remaining_command},
        additional_context=(
            "The leading sleep was dropped and the rest ran at once. The harness "
            "notifies you when that background task ends, so end the turn or do "
            "other work instead of reading its output again."
        ),
    )


def _delay_wait_result(tool_input, command_string, execution_context_label):
    from background_wait_shape_classifier import (
        build_delay_wait_deny_reason,
        delay_wait_in,
        waits_only_briefly,
    )

    delay_wait = delay_wait_in(command_string)
    if delay_wait is None:
        return None
    if delay_wait.target_name == "background-task-output":
        corrected = _without_the_leading_sleep(tool_input, command_string)
        if corrected:
            return corrected
    if waits_only_briefly(command_string, LONGEST_BRIEF_DELAY_SECONDS):
        return None
    return HandlerResult(
        decision="deny",
        reason=build_delay_wait_deny_reason(delay_wait, execution_context_label),
    )
