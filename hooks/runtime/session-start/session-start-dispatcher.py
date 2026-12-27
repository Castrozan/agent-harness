#!/usr/bin/env python3

from __future__ import annotations

import sys

from hook_dispatch import (
    CLAUDE_SURFACE,
    CODEX_SURFACE,
    GROK_SURFACE,
    OPENCODE_SURFACE,
    PI_SURFACE,
    HookHandler,
    dispatched_hook_input_or_exit,
    requested_hook_surface,
    run_handlers,
)
from hook_event_output import emit_context_injection

SESSION_START_HANDLERS = [
    HookHandler(handler_module_name="wellput_hook_handler"),
    HookHandler(
        handler_module_name="session_context_handler", surfaces=(CLAUDE_SURFACE,)
    ),
    HookHandler(handler_module_name="compaction_context_recovery_handler"),
    HookHandler(handler_module_name="herdr_agent_session_report_handler"),
    HookHandler(
        handler_module_name="rex_terminal_context_handler",
        surfaces=(OPENCODE_SURFACE, PI_SURFACE, GROK_SURFACE),
    ),
    HookHandler(
        handler_module_name="servant_identity_handler",
        surfaces=(CLAUDE_SURFACE, CODEX_SURFACE, OPENCODE_SURFACE, GROK_SURFACE),
    ),
    HookHandler(
        handler_module_name="codex_servant_status_handler", surfaces=(CODEX_SURFACE,)
    ),
    HookHandler(handler_module_name="compute_placement_guidance_handler"),
    HookHandler(handler_module_name="memory_guidance_handler"),
]


def main() -> None:
    hook_input = dispatched_hook_input_or_exit(("SessionStart",))
    outcome = run_handlers(hook_input, SESSION_START_HANDLERS, requested_hook_surface())
    emit_context_injection("SessionStart", outcome)
    sys.exit(0)


if __name__ == "__main__":
    main()
