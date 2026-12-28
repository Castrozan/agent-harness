#!/usr/bin/env python3

from __future__ import annotations

from hook_dispatch import CLAUDE_SURFACE, HandlerResult, requested_hook_surface
from wellkept_command import run_wellkept


def handle(hook_input: dict):
    if hook_input.get("source", "") != "compact":
        return None
    surface = requested_hook_surface()
    options = ["--parts", "words"] if surface == CLAUDE_SURFACE else []
    return HandlerResult(additional_context=run_wellkept("restore", surface, hook_input, *options))
