#!/usr/bin/env python3

from __future__ import annotations

from hook_dispatch import HandlerResult

POST_COMPACTION_RECOVERY_DIRECTIVE = (
    "The conversation was just summarized: re-read `HEARTBEAT.md` or `.deep-work/` "
    "before continuing, when either exists."
)


def handle(hook_input: dict):
    if hook_input.get("source", "") != "compact":
        return None
    return HandlerResult(additional_context=POST_COMPACTION_RECOVERY_DIRECTIVE)
