from __future__ import annotations

import os
import shutil
from datetime import datetime
from pathlib import Path

RETAINED_LAUNCH_DIRECTORIES = 10


def state_root_directory() -> Path:
    state_home = os.environ.get("XDG_STATE_HOME")
    base_directory = (
        Path(state_home) if state_home else Path.home() / ".local" / "state"
    )
    return base_directory / "claude-pxpipe"


def launch_is_running(launch_directory: Path) -> bool:
    try:
        os.kill(int(launch_directory.name.rpartition("-")[2]), 0)
    except PermissionError:
        return True
    except (ProcessLookupError, ValueError):
        return False
    return True


def create_launch_directory(state_root: Path) -> Path:
    launch_name = f"{datetime.now():%Y%m%dT%H%M%S}-{os.getpid()}"
    launch_directory = state_root / launch_name
    launch_directory.mkdir(parents=True, exist_ok=False)
    previous_launch_directories = sorted(
        entry
        for entry in state_root.iterdir()
        if entry.is_dir() and entry != launch_directory
    )
    stale_directories = previous_launch_directories[
        : -(RETAINED_LAUNCH_DIRECTORIES - 1)
    ]
    for stale_directory in stale_directories:
        if not launch_is_running(stale_directory):
            shutil.rmtree(stale_directory, ignore_errors=True)
    return launch_directory
