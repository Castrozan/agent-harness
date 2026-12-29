from __future__ import annotations

import os

from hook_dispatch import CLAUDE_SURFACE, HandlerResult, requested_hook_surface

BASH_TOOL_NAME = "Bash"
WAITER_COMMAND_MARKERS = (
    "herdr",
    "wait-for-event",
    "hypruse",
    "docker",
    "ci-watcher",
    "dotfiles-workflow-wait",
    "rebuild",
    "timeout",
)
BACKGROUND_BASH_PATTERNS_REFERENCE_FILE_PATH = (
    "~/.claude/hooks/background-bash-anti-patterns.md"
)
AUTOMATIC_MOVE_VARIABLE = "CLAUDE_CODE_AUTO_BACKGROUND_TIMEOUT_MS"


def handle(hook_input):
    command_string = _foreground_bash_command(hook_input)
    if not any(marker in command_string for marker in WAITER_COMMAND_MARKERS):
        return None
    return _foreground_event_wait_result(hook_input, command_string)


def _foreground_bash_command(hook_input):
    tool_input = hook_input.get("tool_input", {})
    if hook_input.get("tool_name") != BASH_TOOL_NAME or (
        tool_input.get("run_in_background") is True
    ):
        return ""
    command_string = tool_input.get("command", "")
    return command_string if isinstance(command_string, str) else ""


def _foreground_event_wait_result(hook_input, command_string):
    from foreground_event_wait_detectors import (
        build_foreground_event_wait_deny_reason,
        foreground_event_wait_in,
    )

    foreground_event_wait = foreground_event_wait_in(command_string)
    if foreground_event_wait is None:
        return None
    if not foreground_event_wait.waits_on_ci and _claude_moves_it_by_itself(hook_input):
        return None
    return HandlerResult(
        decision="deny",
        reason=build_foreground_event_wait_deny_reason(
            foreground_event_wait, BACKGROUND_BASH_PATTERNS_REFERENCE_FILE_PATH
        ),
    )


def _claude_moves_it_by_itself(hook_input):
    return (
        requested_hook_surface() == CLAUDE_SURFACE
        and AUTOMATIC_MOVE_VARIABLE in os.environ
        and not hook_input.get("agent_id")
    )
