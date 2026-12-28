#!/usr/bin/env python3

from __future__ import annotations

from hook_dispatch import requested_hook_surface
from interactive_session_detection import is_keyboard_driven_interactive_session
from wellkept_command import run_wellkept


def handle(hook_input: dict):
    if hook_input.get("hook_event_name") == "Stop" and is_keyboard_driven_interactive_session():
        run_wellkept("save", requested_hook_surface(), hook_input)
    return None
