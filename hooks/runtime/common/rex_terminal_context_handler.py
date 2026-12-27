from __future__ import annotations

import os

from hook_dispatch import HandlerResult

REX_TERMINAL_CONTEXT = "Rex pane: `$REX_BLOCK`; load `rex` to use panes."


def handle(hook_input: dict):
    if not os.environ.get("REX_BLOCK"):
        return None
    return HandlerResult(additional_context=REX_TERMINAL_CONTEXT)
