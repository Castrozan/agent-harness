import argparse
import json
import os
import struct
import subprocess
import sys
import uuid
from pathlib import Path

CHROME_GLOBAL = Path.home() / ".config/chrome-global"
PROCESS_SCRIPT = Path(__file__).with_name("chrome_process.js")
SESSION_HEADER = struct.pack("<4sI", b"SNSS", 3)
SET_TAB_WINDOW = 0
MAX_SESSION_BYTES = 32 * 1024 * 1024


def session_pairs(profile):
    latest = max((profile / "Sessions").glob("Session_[0-9]*"), default=None)
    if latest is None:
        return set()
    with latest.open("rb") as session:
        if session.read(8) != SESSION_HEADER:
            return set()
        return set(window_assignments(session))


def session_commands(session):
    while session.tell() < MAX_SESSION_BYTES:
        header = session.read(3)
        if len(header) != 3:
            return
        size, command = struct.unpack("<HB", header)
        if size == 0:
            return
        if (command, size) == (SET_TAB_WINDOW, 9):
            yield session.read(8)
        else:
            session.seek(size - 1, 1)


def window_assignments(session):
    for payload in session_commands(session):
        if len(payload) == 8:
            yield struct.unpack("<ii", payload)


def real_chrome_process():
    try:
        owner = os.readlink(CHROME_GLOBAL / "SingletonLock").rpartition("-")[2]
        os.kill(int(owner), 0)
    except OSError as error:
        raise ValueError("Chrome Global is closed") from error
    return owner


def automate(operation, *details):
    result = subprocess.run(
        [
            "/usr/bin/osascript",
            "-l",
            "JavaScript",
            str(PROCESS_SCRIPT),
            operation,
            real_chrome_process(),
            *map(str, details),
        ],
        capture_output=True,
        text=True,
        timeout=30,
    )
    if result.returncode:
        raise ValueError(result.stderr.strip())
    return json.loads(result.stdout)


def verified_windows(windows, profiles):
    sessions = {key: session_pairs(CHROME_GLOBAL / key) for key in profiles}
    for window in windows:
        identity = window["id"]
        owners = {
            key
            for key, pairs in sessions.items()
            for tab in window["tabs"]
            if (identity, tab) in pairs
        }
        if len(owners) == 1:
            yield owners.pop(), identity


def show_page(url):
    windows = automate("list")
    if not windows:
        raise ValueError(f"Chrome has no window; run summon-chrome-global {url}")
    window = windows[0]["id"]
    tab = automate("open", window, url)
    shown = next(entry for entry in automate("list") if entry["id"] == window)
    if shown["active"] != tab:
        raise ValueError(f"Tab {tab} opened in window {window} behind another tab")
    return {"window": window, "tab": tab, "url": url}


def inventory(profiles, windows):
    ordered = {}
    for owner, window in windows:
        ordered.setdefault(owner, []).append(window)
    for key in profiles:
        ordered.setdefault(key, [])
    return [
        {"profile": profiles[key]["name"], "directory": key, "windows": identities}
        for key, identities in ordered.items()
    ]


def select_profile(arguments, profiles):
    if arguments.open_directory is not None:
        return arguments.open_directory
    matches = [
        key
        for key, entry in profiles.items()
        if entry["name"].casefold() == arguments.open.casefold()
    ]
    if len(matches) != 1:
        raise ValueError("Unknown or ambiguous profile. Specify a unique directory.")
    return matches[0]


def create_task_tab(directory, windows):
    for owner, window in windows:
        if owner != directory:
            continue
        marker = f"about:blank#task-{uuid.uuid4().hex}"
        try:
            tab = automate("open", window, marker)
        except (ValueError, KeyError, OSError, subprocess.TimeoutExpired) as error:
            raise ValueError(
                f"{error}. Check DevTools for {marker} before retrying."
            ) from error
        return {"directory": owner, "window": window, "marker": marker, "tab": tab}
    raise ValueError("No verified open window for this profile.")


def main():
    parser = argparse.ArgumentParser(
        prog="chrome-profile",
        description="List Chrome Global profiles and verified open windows on macOS.",
    )
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument(
        "--open",
        metavar="NAME",
        help="Open a marked blank tab in the frontmost verified window by profile display name.",
    )
    selection.add_argument(
        "--open-directory",
        metavar="DIRECTORY",
        help="Open by exact profile directory instead of display name.",
    )
    selection.add_argument(
        "--show",
        metavar="URL",
        help="Show the user a page in the frontmost window of their real Chrome.",
    )
    arguments = parser.parse_args()
    if arguments.show:
        print(json.dumps(show_page(arguments.show)))
        return
    profiles = json.loads((CHROME_GLOBAL / "Local State").read_text())["profile"][
        "info_cache"
    ]
    if any(Path(key).name != key or key in ("", "..", ".") for key in profiles):
        parser.error("Invalid Chrome profile directory")
    windows = list(verified_windows(automate("list"), profiles))
    if (arguments.open, arguments.open_directory) == (None, None):
        print(json.dumps(inventory(profiles, windows)))
        return
    directory = select_profile(arguments, profiles)
    print(json.dumps(create_task_tab(directory, windows)))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, subprocess.TimeoutExpired) as error:
        print(f"chrome-profile: {error}", file=sys.stderr)
        sys.exit(2)
