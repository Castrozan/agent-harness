from __future__ import annotations

import json
import os
import re
import time
from collections import namedtuple

from hook_state_directory import hook_state_directory

FOREGROUND_LIFETIME_SECONDS = 15 * 60
BACKGROUND_LIFETIME_SECONDS = 60 * 60
CLOCK_GRANULARITY_SECONDS = 0.02

ShellWindow = namedtuple(
    "ShellWindow", "path session_id opened_at in_background task_id"
)


def open_window(hook_input: dict) -> None:
    _write(
        ShellWindow(
            _window_path(hook_input),
            hook_input.get("session_id", ""),
            time.time() - CLOCK_GRANULARITY_SECONDS,
            False,
            "",
        )
    )


def keep_window_in_background(window: ShellWindow, task_id: str) -> None:
    _write(window._replace(in_background=True, task_id=task_id))


def window_of(hook_input: dict) -> ShellWindow | None:
    return _read(_window_path(hook_input))


def background_task_id(hook_input: dict) -> str:
    response = hook_input.get("tool_response")
    if not isinstance(response, dict):
        return ""
    return str(response.get("backgroundTaskId") or "")


def outlived_its_foreground_wait(window: ShellWindow, hook_input: dict) -> bool:
    tool_input = hook_input["tool_input"]
    if tool_input.get("background") is True:
        return True
    foreground_wait = tool_input.get("timeout") or tool_input.get("yield_time_ms")
    if not isinstance(foreground_wait, int | float):
        return False
    return (time.time() - window.opened_at) * 1000 >= foreground_wait


def close_window(window: ShellWindow) -> None:
    try:
        os.remove(window.path)
    except FileNotFoundError:
        pass


def open_windows() -> list[ShellWindow]:
    windows = []
    for entry in os.scandir(_windows_directory()):
        window = None if "." in entry.name else _read(entry.path)
        if window is None:
            continue
        if _has_expired(window):
            close_window(window)
        else:
            windows.append(window)
    return windows


def author_of_change(changed_at: float, windows: list[ShellWindow]) -> str | None:
    covering = [window for window in windows if window.opened_at <= changed_at]
    foreground = [window for window in covering if not window.in_background]
    if foreground:
        return max(foreground, key=lambda window: window.opened_at).session_id
    background_sessions = {window.session_id for window in covering}
    return background_sessions.pop() if len(background_sessions) == 1 else None


def _has_expired(window: ShellWindow) -> bool:
    lifetime = (
        BACKGROUND_LIFETIME_SECONDS
        if window.in_background
        else FOREGROUND_LIFETIME_SECONDS
    )
    return time.time() - window.opened_at > lifetime


def _windows_directory() -> str:
    directory = os.path.join(hook_state_directory(), "shell-command-windows")
    os.makedirs(directory, mode=0o700, exist_ok=True)
    return directory


def _window_path(hook_input: dict) -> str:
    tool_input = hook_input.get("tool_input")
    command = tool_input.get("command", "") if isinstance(tool_input, dict) else ""
    call_identity = hook_input.get("tool_use_id") or _digest(str(command))
    identity = f"{hook_input.get('session_id', '')}-{call_identity}"
    name = re.sub(r"[^A-Za-z0-9_-]", "_", identity)
    return os.path.join(_windows_directory(), name)


def _digest(command: str) -> str:
    import hashlib

    return hashlib.sha256(command.encode("utf-8", "surrogateescape")).hexdigest()[:24]


def _write(window: ShellWindow) -> None:
    temporary_path = f"{window.path}.{os.getpid()}"
    with open(temporary_path, "w") as window_file:
        json.dump(window[1:], window_file)
    os.replace(temporary_path, window.path)


def _read(path: str) -> ShellWindow | None:
    try:
        with open(path) as window_file:
            return ShellWindow(path, *json.load(window_file))
    except (OSError, ValueError):
        return None
