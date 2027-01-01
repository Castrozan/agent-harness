#!/usr/bin/env python3

from __future__ import annotations

import sys

from hook_dispatch import (
    CODEX_SURFACE,
    GROK_SURFACE,
    OPENCODE_SURFACE,
    HookHandler,
    dispatched_hook_input_or_exit,
    requested_hook_surface,
    run_handlers,
)
from hook_event_output import emit_context_injection

USER_PROMPT_SUBMIT_HANDLERS = [
    HookHandler(
        handler_module_name="codex_servant_status_handler", surfaces=(CODEX_SURFACE,)
    ),
    HookHandler(handler_module_name="named_servant_peer_handler"),
    HookHandler(handler_module_name="supervised_session_prompt_card_handler"),
    HookHandler(
        handler_module_name="replay_hook_handler",
        surfaces=(CODEX_SURFACE, OPENCODE_SURFACE, GROK_SURFACE),
    ),
    HookHandler(handler_module_name="announcement_handler"),
]


def main() -> None:
    hook_input = dispatched_hook_input_or_exit(("UserPromptSubmit",))
    outcome = run_handlers(
        hook_input, USER_PROMPT_SUBMIT_HANDLERS, requested_hook_surface()
    )
    emit_context_injection("UserPromptSubmit", outcome)
    sys.exit(0)


if __name__ == "__main__":
    main()
