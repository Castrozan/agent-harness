#!/usr/bin/env python3

from __future__ import annotations

from hook_dispatch import HandlerResult

POST_COMPACTION_RECOVERY_DIRECTIVE = (
    "POST-COMPACTION RECOVERY: the conversation was just summarized, so re-read any "
    "active HEARTBEAT.md or .deep-work/*/PLAN.md tracker on disk and restore the durable "
    "state before continuing: the deep-work path and plan phase, the user's requirements, "
    "the files already modified, the test and rebuild results, the key decisions, and the "
    "pre-work git SHA. Verbose tool outputs and raw research dumps are droppable; do not "
    "reconstruct them."
)


def handle(hook_input: dict):
    if hook_input.get("source", "") != "compact":
        return None
    return HandlerResult(additional_context=POST_COMPACTION_RECOVERY_DIRECTIVE)
