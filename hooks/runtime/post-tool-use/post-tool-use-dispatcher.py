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
from hook_event_output import emit_post_tool_use_outcome

SHELL_CHANGES_HANDLER = HookHandler(
    handler_module_name="attribute_shell_changes_handler", tool_matcher="Bash"
)
REPLAY_HANDLER = HookHandler(
    handler_module_name="replay_hook_handler", tool_matcher="Bash|Edit|Write"
)
OPENCODE_REPLAY_NOTICE_HANDLER = HookHandler(
    handler_module_name="replay_hook_handler",
    tool_matcher="read|grep|glob",
    surfaces=(OPENCODE_SURFACE,),
)
POST_TOOL_USE_HANDLERS = [
    SHELL_CHANGES_HANDLER,
    HookHandler(
        handler_module_name="record_codex_skill_read_handler",
        tool_matcher="Bash",
        surfaces=(CODEX_SURFACE,),
    ),
    HookHandler(
        handler_module_name="record_skill_invocation_handler",
        tool_matcher="Skill",
        surfaces=(CLAUDE_SURFACE, OPENCODE_SURFACE, GROK_SURFACE),
    ),
    HookHandler(handler_module_name="auto_format_handler", tool_matcher="Edit|Write"),
    HookHandler(
        handler_module_name="record_changed_nix_file_handler", tool_matcher="Edit|Write"
    ),
    HookHandler(
        handler_module_name="record_dotfiles_write_handler", tool_matcher="Edit|Write"
    ),
    HookHandler(
        handler_module_name="line_count_limit_guard_handler", tool_matcher="Edit|Write"
    ),
    HookHandler(handler_module_name="code_shape_handler", tool_matcher="Edit|Write"),
    HookHandler(
        handler_module_name="commit_dotfiles_edit_handler", tool_matcher="Edit|Write"
    ),
    REPLAY_HANDLER,
    OPENCODE_REPLAY_NOTICE_HANDLER,
    HookHandler(handler_module_name="wellkept_deliver_handler", surfaces=(GROK_SURFACE,)),
    HookHandler(handler_module_name="announcement_handler"),
]


def main() -> None:
    hook_input = dispatched_hook_input_or_exit(("PostToolUse", "PostToolUseFailure"))
    if hook_input.get("hook_event_name") == "PostToolUseFailure":
        run_handlers(
            hook_input,
            [REPLAY_HANDLER, SHELL_CHANGES_HANDLER],
            requested_hook_surface(),
        )
        sys.exit(0)
    outcome = run_handlers(hook_input, POST_TOOL_USE_HANDLERS, requested_hook_surface())
    emit_post_tool_use_outcome(outcome)
    sys.exit(0)


if __name__ == "__main__":
    main()
