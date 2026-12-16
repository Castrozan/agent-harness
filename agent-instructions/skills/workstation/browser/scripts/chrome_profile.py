import argparse
import json
import struct
import subprocess
import sys
import uuid
from pathlib import Path

CHROME_GLOBAL = Path.home() / ".config/chrome-global"
SESSION_HEADER = struct.pack("<4sI", b"SNSS", 3)
SET_TAB_WINDOW = 0
MAX_SESSION_BYTES = 32 * 1024 * 1024


def session_pairs(profile):
    latest = max((profile / "Sessions").glob("Session_[0-9]*"), default=None)
    if latest is None:
        return set()
    pairs = set()
    with latest.open("rb") as session:
        if session.read(8) != SESSION_HEADER:
            return pairs
        while session.tell() < MAX_SESSION_BYTES:
            header = session.read(3)
            if len(header) != 3:
                break
            size, command = struct.unpack("<HB", header)
            if size == 0:
                break
            if command == SET_TAB_WINDOW and size == 9:
                payload = session.read(8)
                if len(payload) != 8:
                    break
                pairs.add(struct.unpack("<ii", payload))
            else:
                session.seek(size - 1, 1)
    return pairs


def automate(script, *arguments):
    result = subprocess.run(
        ["/usr/bin/osascript", "-l", "JavaScript", "-", *arguments],
        input=script,
        capture_output=True,
        text=True,
        timeout=5,
    )
    if result.returncode:
        raise ValueError(result.stderr.strip())
    return json.loads(result.stdout)


def live_windows():
    return automate("""
        const chrome = Application("Google Chrome")
        const windows = chrome.running() ? chrome.windows() : []
        JSON.stringify(windows.filter(w => w.mode() === "normal").map(w => ({
            id: Number(w.id()), tabs: w.tabs.id().map(Number)
        })))
    """)


def verified_windows(windows, profiles):
    sessions = {key: session_pairs(CHROME_GLOBAL / key) for key in profiles}
    for window in windows:
        identity = window["id"]
        owners = {
            key: tab
            for key, pairs in sessions.items()
            for tab in window["tabs"]
            if (identity, tab) in pairs
        }
        if len(owners) == 1:
            directory, witness = owners.popitem()
            yield directory, identity, witness


def open_tab(window, witness, marker):
    return automate(
        """
        function run(args) {
            const [windowID, witness, marker] = args
            const chrome = Application("Google Chrome")
            if (!chrome.running()) throw Error("Chrome closed")
            const target = chrome.windows.byId(windowID)
            if (target.mode() !== "normal" || !target.tabs.id().includes(witness))
                throw Error("Window changed, check the profile again")
            target.tabs.push(chrome.Tab({url: marker}))
            return JSON.stringify(target.tabs.whose({url: marker}).id())
        }
    """,
        str(window),
        str(witness),
        marker,
    )


def main():
    parser = argparse.ArgumentParser(
        description="List Chrome Global profiles and verified open windows on macOS."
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
    arguments = parser.parse_args()
    profiles = json.loads((CHROME_GLOBAL / "Local State").read_text())["profile"][
        "info_cache"
    ]
    if any(Path(key).name != key or key in ("", "..", ".") for key in profiles):
        parser.error("Invalid Chrome profile directory")
    windows = list(verified_windows(live_windows(), profiles))
    if arguments.open is None and arguments.open_directory is None:
        print(
            json.dumps(
                [
                    {
                        "profile": profiles[key]["name"],
                        "directory": key,
                        "windows": [
                            window for owner, window, _ in windows if owner == key
                        ],
                    }
                    for key in dict.fromkeys(
                        [owner for owner, _, _ in windows] + list(profiles)
                    )
                ]
            )
        )
        return
    if arguments.open_directory is not None:
        matches = [key for key in profiles if key == arguments.open_directory]
    else:
        matches = [
            key
            for key, entry in profiles.items()
            if entry["name"].casefold() == arguments.open.casefold()
        ]
    if len(matches) != 1:
        parser.error(
            "Unknown or ambiguous profile. List profiles and specify a unique directory."
        )
    for owner, window, witness in windows:
        if owner == matches[0]:
            marker = f"about:blank#task-{uuid.uuid4().hex}"
            try:
                tabs = open_tab(window, witness, marker)
                if len(tabs) != 1:
                    raise ValueError("Could not confirm tab creation")
            except (ValueError, subprocess.TimeoutExpired) as error:
                sys.exit(f"{error}. Check DevTools for {marker} before retrying.")
            print(
                json.dumps(
                    {
                        "directory": owner,
                        "window": window,
                        "marker": marker,
                        "tab": tabs[0],
                    }
                )
            )
            return
    parser.error("No verified open window for this profile.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, subprocess.TimeoutExpired) as error:
        sys.exit(f"chrome-profile: {error}")
