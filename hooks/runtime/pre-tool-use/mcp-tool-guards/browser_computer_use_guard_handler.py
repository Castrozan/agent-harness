from __future__ import annotations

import json
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

_MODULE_DIRECTORY = Path(__file__).resolve().parent
for _shared_module_candidate_directory in [_MODULE_DIRECTORY] + [
    ancestor / "common" for ancestor in _MODULE_DIRECTORY.parents
]:
    _shared_module_candidate_path = str(_shared_module_candidate_directory)
    if (
        _shared_module_candidate_directory.is_dir()
        and _shared_module_candidate_path not in sys.path
    ):
        sys.path.insert(0, _shared_module_candidate_path)

from hook_dispatch import HandlerResult  # noqa: E402

COMPUTER_USE_TOOL_NAME_PREFIX = re.compile(r".*desktop[-_]computer[-_]use[-_]+")
WEB_ADDRESS = re.compile(r"\s*https?:", re.IGNORECASE)
WINDOW_REFERENCE = re.compile(r"w?(\d+)")
WINDOW_DISCOVERY_ACTION = "windows"
WINDOW_LOOKUP_TIMEOUT_SECONDS = 2
BROWSER_APPLICATION_NAMES = frozenset(
    {
        "app.zen-browser.zen",
        "arc",
        "brave browser",
        "chromium",
        "com.apple.safari",
        "com.brave.browser",
        "com.google.chrome",
        "com.google.chrome.canary",
        "com.microsoft.edgemac",
        "company.thebrowser.browser",
        "firefox",
        "google chrome",
        "google chrome canary",
        "microsoft edge",
        "org.chromium.chromium",
        "org.mozilla.firefox",
        "safari",
        "zen",
    }
)
LIST_DESKTOP_WINDOWS_SCRIPT = (
    "ObjC.import('CoreGraphics');"
    "JSON.stringify(ObjC.deepUnwrap(ObjC.castRefToObject("
    "$.CGWindowListCopyWindowInfo(0, 0))).map(function (window) {"
    "return [window.kCGWindowNumber, window.kCGWindowOwnerName];})))"
)
DENIAL_REASON = (
    "Computer use never drives a browser. Load the browser skill and use the "
    "chrome-devtools CLI: its click, fill and press_key commands dispatch real "
    "input events, and take_snapshot and take_screenshot observe the page. "
    "If chrome-devtools cannot do this, report that instead of working around it."
)


@dataclass(frozen=True)
class DesktopWindow:
    identifier: int
    owner_name: str


def open_desktop_windows() -> list[DesktopWindow]:
    try:
        completed_lookup = subprocess.run(
            [
                "/usr/bin/osascript",
                "-l",
                "JavaScript",
                "-e",
                LIST_DESKTOP_WINDOWS_SCRIPT,
            ],
            capture_output=True,
            text=True,
            timeout=WINDOW_LOOKUP_TIMEOUT_SECONDS,
            check=False,
        )
        window_rows = json.loads(completed_lookup.stdout)
    except (OSError, subprocess.SubprocessError, json.JSONDecodeError):
        return []
    return [DesktopWindow(*window_row) for window_row in window_rows]


def is_browser_name(application_name) -> bool:
    if not isinstance(application_name, str):
        return False
    wanted = application_name.strip().lower().removesuffix(".app")
    return any(
        wanted == browser_name or wanted in browser_name.split()
        for browser_name in BROWSER_APPLICATION_NAMES
    )


def targets_browser(window_name) -> bool:
    if not isinstance(window_name, str):
        return False
    reference = WINDOW_REFERENCE.fullmatch(window_name.strip())
    if reference is None:
        return is_browser_name(window_name)
    return any(
        desktop_window.identifier == int(reference[1])
        and is_browser_name(desktop_window.owner_name)
        for desktop_window in open_desktop_windows()
    )


def opens_web_address(tool_input) -> bool:
    files = tool_input.get("files")
    return isinstance(files, list) and any(
        WEB_ADDRESS.match(str(file)) for file in files
    )


def scripts_browser(tool_input) -> bool:
    quoted_names = re.findall(r"[\"']([^\"']+)[\"']", str(tool_input.get("code", "")))
    return any(
        name.strip().lower() in BROWSER_APPLICATION_NAMES or WEB_ADDRESS.match(name)
        for name in quoted_names
    )


def drives_browser(tool_input) -> bool:
    return (
        is_browser_name(tool_input.get("app"))
        or targets_browser(tool_input.get("window"))
        or opens_web_address(tool_input)
        or scripts_browser(tool_input)
    )


def handle(hook_input):
    action = COMPUTER_USE_TOOL_NAME_PREFIX.sub("", hook_input.get("tool_name", ""))
    tool_input = hook_input.get("tool_input", {}) or {}
    if action == WINDOW_DISCOVERY_ACTION or not drives_browser(tool_input):
        return None
    return HandlerResult(decision="deny", reason=DENIAL_REASON)
