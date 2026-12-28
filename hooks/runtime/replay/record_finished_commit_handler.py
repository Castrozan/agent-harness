from __future__ import annotations

import os


def handle(hook_input: dict) -> None:
    tool_input = hook_input.get("tool_input")
    command = tool_input.get("command") if isinstance(tool_input, dict) else None
    if not isinstance(command, str) or "commit" not in command:
        return
    from shell_command_windows import (
        background_task_id,
        outlived_its_foreground_wait,
        window_of,
    )

    window = window_of(hook_input)
    if window is None:
        return
    from finished_commits import await_background_commits, remember_finished_commits

    directory = hook_input.get("cwd") or os.getcwd()
    task_id = background_task_id(hook_input)
    if task_id or outlived_its_foreground_wait(window, hook_input):
        await_background_commits(
            window.session_id, command, directory, window.opened_at, task_id
        )
        return
    remember_finished_commits(
        window.session_id, command, directory, window.opened_at
    )
