from __future__ import annotations

import os


def handle(hook_input: dict) -> None:
    tool_input = hook_input.get("tool_input")
    command = tool_input.get("command") if isinstance(tool_input, dict) else None
    if not isinstance(command, str) or "commit" not in command:
        return
    from shell_command_windows import window_of

    window = window_of(hook_input)
    if window is None:
        return
    from finished_commits import remember_finished_commits

    remember_finished_commits(
        window.session_id,
        command,
        hook_input.get("cwd") or os.getcwd(),
        window.opened_at,
    )
