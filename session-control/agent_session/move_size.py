from __future__ import annotations

import subprocess
from pathlib import Path

from .move_place import MoveFailed, Place

LARGE_MEBIBYTES = 200


def _mebibytes(path: Path) -> int:
    listed = subprocess.run(
        ["du", "-sk", str(path)], capture_output=True, text=True, check=False
    ).stdout.split()
    return int(listed[0]) // 1024 if listed else 0


def refuse_large(paths: list[Path], place: Place, may_stay: bool) -> None:
    sizes = {path: _mebibytes(path) for path in paths}
    if sum(sizes.values()) <= LARGE_MEBIBYTES:
        return
    listed = ", ".join(f"{path} ({size} MiB)" for path, size in sizes.items())
    advice = (
        "Delete what can be made again, or pass --leave-large to leave them here."
        if may_stay
        else f"Copy it to {place.host} yourself, then move there."
    )
    raise MoveFailed(
        f"over {LARGE_MEBIBYTES} MiB would travel while no session runs: {listed}. "
        f"{advice}"
    )
