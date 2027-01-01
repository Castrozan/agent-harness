#!/usr/bin/env python3

from __future__ import annotations

import sys

from hook_dispatch import (
    CLAUDE_SURFACE,
    CODEX_SURFACE,
    GROK_SURFACE,
    OPENCODE_SURFACE,
    HookHandler,
    dispatched_hook_input_or_exit,
    requested_hook_surface,
    run_handlers,
)
from hook_event_output import emit_pretooluse_decision

PRE_TOOL_USE_HANDLERS = [
    HookHandler(
        handler_module_name="unjudged_command_contract_handler", tool_matcher=None
    ),
    HookHandler(
        handler_module_name="uncommitted_dotfiles_write_gate_handler",
        tool_matcher=None,
    ),
    HookHandler(
        handler_module_name="mark_clean_dotfiles_before_edit_handler",
        tool_matcher="Write|Edit",
    ),
    HookHandler(
        handler_module_name="prohibited_command_guard_handler", tool_matcher=None
    ),
    HookHandler(
        handler_module_name="prohibited_words_guard_handler", tool_matcher=None
    ),
    HookHandler(
        handler_module_name="worktree_location_guard_handler", tool_matcher="Bash"
    ),
    HookHandler(
        handler_module_name="merge_request_assignee_guard_handler",
        tool_matcher="Bash",
    ),
    HookHandler(
        handler_module_name="workspace_directory_injector_handler",
        tool_matcher="Bash",
        surfaces=(CLAUDE_SURFACE,),
    ),
    HookHandler(
        handler_module_name="delay_wait_guard_handler",
        tool_matcher="Bash|Monitor",
    ),
    HookHandler(
        handler_module_name="background_bash_anti_pattern_validator_handler",
        tool_matcher="Bash",
        surfaces=(CLAUDE_SURFACE, OPENCODE_SURFACE, GROK_SURFACE),
    ),
    HookHandler(
        handler_module_name="foreground_event_wait_guard_handler",
        tool_matcher="Bash",
    ),
    HookHandler(
        handler_module_name="screen_taking_guard_handler",
        tool_matcher=r"Bash|.*desktop[-_]computer[-_]use.*",
    ),
    HookHandler(
        handler_module_name="browser_computer_use_guard_handler",
        tool_matcher=r".*desktop[-_]computer[-_]use.*",
    ),
    HookHandler(
        handler_module_name="blocked_skill_invocation_guard_handler",
        tool_matcher="Skill",
        surfaces=(CLAUDE_SURFACE, OPENCODE_SURFACE, GROK_SURFACE),
    ),
    HookHandler(
        handler_module_name="question_tool_guard_handler",
        tool_matcher="AskUserQuestion|question|request_user_input",
    ),
    HookHandler(
        handler_module_name="saved_command_output_read_guard_handler",
        tool_matcher="Read",
        surfaces=(CLAUDE_SURFACE,),
    ),
    HookHandler(
        handler_module_name="url_to_skill_router_handler",
        tool_matcher="WebFetch",
        surfaces=(CLAUDE_SURFACE, OPENCODE_SURFACE, GROK_SURFACE),
    ),
    HookHandler(
        handler_module_name="monitor_streaming_pattern_validator_handler",
        tool_matcher="Monitor",
        surfaces=(CLAUDE_SURFACE,),
    ),
    HookHandler(
        handler_module_name="agent_instruction_file_authoring_router_handler",
        tool_matcher="Write|Edit",
    ),
    HookHandler(
        handler_module_name="skill_gated_file_router_handler",
        tool_matcher="Write|Edit",
    ),
    HookHandler(
        handler_module_name="directory_entry_guard_handler",
        tool_matcher="Write|Edit",
    ),
    HookHandler(
        handler_module_name="tests_and_checks_authoring_guard_handler",
        tool_matcher="Write|Edit|NotebookEdit",
    ),
    HookHandler(
        handler_module_name="subagent_model_guard_handler",
        tool_matcher="Agent",
        surfaces=(CLAUDE_SURFACE,),
    ),
    HookHandler(
        handler_module_name="workflow_budget_guard_handler",
        tool_matcher="Workflow",
        surfaces=(CLAUDE_SURFACE,),
    ),
]


REPLAY_HANDLER = HookHandler(
    handler_module_name="replay_hook_handler",
    tool_matcher="Read|Grep|Glob|Bash|Write|Edit|NotebookEdit",
    surfaces=(CLAUDE_SURFACE, CODEX_SURFACE, OPENCODE_SURFACE, GROK_SURFACE),
)
SHELL_WINDOW_HANDLER = HookHandler(
    handler_module_name="open_shell_window_handler", tool_matcher="Bash"
)


def main() -> None:
    hook_input = dispatched_hook_input_or_exit(("PreToolUse",))
    outcome = run_handlers(hook_input, PRE_TOOL_USE_HANDLERS, requested_hook_surface())
    if outcome.decision not in ("block", "deny"):
        noted = run_handlers(
            hook_input, [REPLAY_HANDLER, SHELL_WINDOW_HANDLER], requested_hook_surface()
        )
        outcome.additional_context_fragments += noted.additional_context_fragments
        outcome.system_message_fragments += noted.system_message_fragments
    emit_pretooluse_decision(outcome)
    sys.exit(0)


if __name__ == "__main__":
    main()
