import json
import os
from pathlib import Path
import subprocess
import sys


COMMAND_TIMEOUT_SECONDS = 5
OPENABLE_URL_PREFIXES = ("https://", "http://")
MULTIPLEXER_CLIENT_PROCESS_NAME = "herdr"


def run_quietly(*command: str) -> str:
    try:
        completed = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=COMMAND_TIMEOUT_SECONDS,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return ""
    return completed.stdout


def parent_process_id(process_id: int) -> int:
    try:
        process_status = Path(f"/proc/{process_id}/stat").read_text()
    except OSError:
        return 0
    fields_after_process_name = process_status.rpartition(")")[2].split()
    return int(fields_after_process_name[1])


def process_ancestry(process_id: int) -> list[int]:
    ancestry = []
    while process_id > 1:
        ancestry.append(process_id)
        process_id = parent_process_id(process_id)
    return ancestry


def multiplexer_client_process_ids() -> list[int]:
    client_process_ids = []
    for process_directory in Path("/proc").glob("[0-9]*"):
        try:
            process_name = (process_directory / "comm").read_text().strip()
        except OSError:
            continue
        if process_name == MULTIPLEXER_CLIENT_PROCESS_NAME:
            client_process_ids.append(int(process_directory.name))
    return client_process_ids


def window_address_by_process_id() -> dict[int, str]:
    try:
        windows = json.loads(run_quietly("hyprctl", "clients", "-j"))
    except json.JSONDecodeError:
        return {}
    return {window["pid"]: window["address"] for window in windows}


def sending_terminal_window_address() -> str:
    window_addresses = window_address_by_process_id()
    for starting_process_id in [os.getpid(), *multiplexer_client_process_ids()]:
        for ancestor_process_id in process_ancestry(starting_process_id):
            if ancestor_process_id in window_addresses:
                return window_addresses[ancestor_process_id]
    return ""


def focus_sending_session() -> None:
    workspace_id = os.environ.get("HERDR_WORKSPACE_ID", "")
    tab_id = os.environ.get("HERDR_TAB_ID", "")
    if workspace_id:
        run_quietly("herdr", "workspace", "focus", workspace_id)
    if tab_id:
        run_quietly("herdr", "tab", "focus", tab_id)
    window_address = sending_terminal_window_address()
    if window_address:
        run_quietly("hyprctl", "dispatch", "focuswindow", f"address:{window_address}")


def main() -> None:
    target_url = sys.argv[1] if len(sys.argv) > 1 else ""
    if target_url.startswith(OPENABLE_URL_PREFIXES):
        run_quietly("xdg-open", target_url)
        return
    focus_sending_session()


if __name__ == "__main__":
    main()
