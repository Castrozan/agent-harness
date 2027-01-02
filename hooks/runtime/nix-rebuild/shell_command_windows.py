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

NAMES_THE_PATH = 3
NAMES_ITS_FOLDER = 2
POINTS_AT_THE_TREE = 1
POINTS_ELSEWHERE = 0

ShellWindow = namedtuple(
    "ShellWindow",
    "path session_id opened_at in_background task_id command working_trees"
    " working_directory dirty_before",
    defaults=("", (), "", {}),
)


def open_window(
    hook_input: dict, working_trees: list[str], dirty_before: dict[str, list[str]]
) -> None:
    window_path = _window_path(hook_input)
    _write_json(_dirty_before_path(window_path), dirty_before)
    _write(
        ShellWindow(
            window_path,
            hook_input.get("session_id", ""),
            time.time() - CLOCK_GRANULARITY_SECONDS,
            False,
            "",
            str(hook_input["tool_input"].get("command", "")),
            working_trees,
            hook_input.get("cwd") or os.getcwd(),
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


def with_dirty_before(window: ShellWindow) -> ShellWindow:
    try:
        with open(_dirty_before_path(window.path)) as file:
            return window._replace(dirty_before=json.load(file))
    except (OSError, ValueError):
        return window


def close_window(window: ShellWindow) -> bool:
    closed = _remove(window.path)
    _remove(_dirty_before_path(window.path))
    return closed


def _remove(path: str) -> bool:
    try:
        os.remove(path)
    except FileNotFoundError:
        return False
    return True


def open_windows(session_id: str = "") -> list[ShellWindow]:
    prefix = _file_name(session_id)
    windows = []
    for entry in os.scandir(_windows_directory()):
        if not entry.name.startswith(prefix):
            continue
        window = None if "." in entry.name else _read(entry.path)
        if window is None:
            continue
        if _has_expired(window):
            close_window(window)
        else:
            windows.append(window)
    return windows


def claim_of(window: ShellWindow, path: str, working_tree: str) -> int:
    if working_tree not in window.working_trees:
        return POINTS_ELSEWHERE
    if _names(os.path.basename(path), window.command):
        return NAMES_THE_PATH
    folder = os.path.dirname(path)
    if folder != working_tree:
        folder_name = os.path.basename(folder)
        places = (window.command, window.working_directory)
        if any(_names(folder_name, place) for place in places):
            return NAMES_ITS_FOLDER
    return POINTS_AT_THE_TREE


def _names(name: str, text: str) -> bool:
    return name in text and bool(
        re.search(rf"(?<![\w.-]){re.escape(name)}(?![\w-]|\.\w)", text)
    )


def _has_expired(window: ShellWindow) -> bool:
    lifetime = (
        BACKGROUND_LIFETIME_SECONDS
        if window.in_background
        else FOREGROUND_LIFETIME_SECONDS
    )
    return time.time() - window.opened_at > lifetime


def _dirty_before_path(window_path: str) -> str:
    directory = _state_directory("shell-command-dirty-paths")
    return os.path.join(directory, os.path.basename(window_path))


def _windows_directory() -> str:
    return _state_directory("shell-command-windows")


def _state_directory(name: str) -> str:
    directory = os.path.join(hook_state_directory(), name)
    os.makedirs(directory, mode=0o700, exist_ok=True)
    return directory


def _window_path(hook_input: dict) -> str:
    tool_input = hook_input.get("tool_input")
    command = tool_input.get("command", "") if isinstance(tool_input, dict) else ""
    call_identity = hook_input.get("tool_use_id") or _digest(str(command))
    name = _file_name(f"{hook_input.get('session_id', '')}-{call_identity}")
    return os.path.join(_windows_directory(), name)


def _file_name(identity: str) -> str:
    return re.sub(r"[^A-Za-z0-9_-]", "_", identity)


def _digest(command: str) -> str:
    import hashlib

    return hashlib.sha256(command.encode("utf-8", "surrogateescape")).hexdigest()[:24]


def _write(window: ShellWindow) -> None:
    _write_json(window.path, window[1:-1])


def _write_json(path: str, content: object) -> None:
    temporary_path = f"{path}.{os.getpid()}"
    with open(temporary_path, "w") as file:
        json.dump(content, file)
    os.replace(temporary_path, path)


def _read(path: str) -> ShellWindow | None:
    try:
        with open(path) as window_file:
            return ShellWindow(path, *json.load(window_file))
    except (OSError, TypeError, ValueError):
        return None
