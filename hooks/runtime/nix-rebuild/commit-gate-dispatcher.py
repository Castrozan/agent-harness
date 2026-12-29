#!/usr/bin/env python3

from __future__ import annotations

import sys

from hook_dispatch import (
    HookHandler,
    dispatched_hook_input_or_exit,
    requested_hook_surface,
    run_handlers,
)
from hook_event_output import (
    emit_post_tool_use_outcome,
    emit_pretooluse_decision,
    emit_stop_decision,
)


def main() -> None:
    hook_input = dispatched_hook_input_or_exit(("PreToolUse", "PostToolUse", "Stop"))
    event_name = hook_input["hook_event_name"]
    if event_name == "PreToolUse":
        _before_tool(hook_input)
    elif event_name == "PostToolUse":
        _after_tool(hook_input)
    else:
        emit_stop_decision(
            _outcome(hook_input, ("uncommitted_dotfiles_stop_handler", None))
        )
    sys.exit(0)


def _before_tool(hook_input: dict) -> None:
    outcome = _outcome(
        hook_input,
        ("uncommitted_dotfiles_write_gate_handler", None),
        ("mark_clean_dotfiles_before_edit_handler", "Write|Edit"),
        ("prohibited_command_guard_handler", None),
    )
    if outcome.decision != "deny":
        _outcome(hook_input, ("open_shell_window_handler", "Bash"))
    emit_pretooluse_decision(outcome)


def _after_tool(hook_input: dict) -> None:
    emit_post_tool_use_outcome(
        _outcome(
            hook_input,
            ("attribute_shell_changes_handler", "Bash"),
            ("record_dotfiles_write_handler", "Write|Edit"),
            ("commit_dotfiles_edit_handler", "Write|Edit"),
        )
    )


def _outcome(hook_input: dict, *modules_and_matchers: tuple[str, str | None]):
    handlers = [
        HookHandler(handler_module_name=module_name, tool_matcher=tool_matcher)
        for module_name, tool_matcher in modules_and_matchers
    ]
    return run_handlers(hook_input, handlers, requested_hook_surface())


if __name__ == "__main__":
    main()
