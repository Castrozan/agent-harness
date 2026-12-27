from __future__ import annotations

import os

from hook_dispatch import HandlerResult

REX_TERMINAL_CONTEXT = (
    "Your pane is the Rex block in `$REX_BLOCK`. Load the `rex` skill before using "
    "panes, tabs or other machines."
)


def handle(hook_input: dict):
    if not os.environ.get("REX_BLOCK"):
        return None
    return HandlerResult(additional_context=REX_TERMINAL_CONTEXT)
