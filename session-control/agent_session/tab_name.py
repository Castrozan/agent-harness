from __future__ import annotations

import sys
from pathlib import Path

from . import rex_block

sys.path.append(
    str(Path(__file__).resolve().parents[2] / "harnesses" / "clawde" / "scripts")
)

from terminal_multiplexers.rex.worn_names import (  # noqa: E402
    name_without_servant,
    read_worn_names,
)


def names_around(block_identifier: str) -> tuple[str, str]:
    view = rex_block.session_view(block_identifier)
    session_name = view.get("label") or ""
    for window in view.get("windows", []):
        if block_identifier in rex_block.blocks_in(window):
            tab_name = name_without_servant(
                window["window_id"], window.get("label"), read_worn_names()
            )
            return session_name, tab_name or ""
    return session_name, ""
