from __future__ import annotations

import json
import sqlite3
import subprocess
import tempfile
from contextlib import closing
from pathlib import Path

from .move_find import Conversation
from .move_place import MoveFailed, Place

RETIRED_SESSIONS = ".local/state/agent-session/moved"
OPENCODE_IMPORT_SCRIPT = """
set -e
exported=$1 directory=$2
shift 2
cd "$directory"
for session in "$@"; do
    opencode session import "$exported/$session.json"
    opencode api post "/api/session/$session/move" \\
        --data "$(printf '{"directory":"%s"}' "$directory")"
done
rm -r "$exported"
"""


def _opencode_family(identifier: str, home: str) -> list[str]:
    database = Path(home) / ".local/share/opencode/opencode.db"
    family = [identifier]
    with closing(sqlite3.connect(f"file:{database}?mode=ro", uri=True)) as connection:
        for parent in family:
            family += [
                row[0]
                for row in connection.execute(
                    "select id from session where parent_id = ?", (parent,)
                )
            ]
    return family


def carry_opencode(
    conversation: Conversation, source: Place, place: Place, directory: str
) -> None:
    if place.host is None:
        source.run(
            'opencode api post "/api/session/$1/move" --data "$2"',
            conversation.identifier,
            json.dumps({"directory": directory}),
        )
        return
    family = _opencode_family(conversation.identifier, source.home)
    with tempfile.TemporaryDirectory(prefix="agent-session-move-") as folder:
        for session in family:
            with (Path(folder) / f"{session}.json").open("w") as exported:
                completed = subprocess.run(
                    ["opencode", "session", "export", session],
                    stdin=subprocess.DEVNULL,
                    stdout=exported,
                    stderr=subprocess.PIPE,
                    text=True,
                    check=False,
                )
            if completed.returncode != 0:
                raise MoveFailed(f"OpenCode export failed: {completed.stderr.strip()}")
        arrival = f"{place.home}/{RETIRED_SESSIONS}/{Path(folder).name}"
        complaint = place.send(folder, ["."], arrival)
        if complaint:
            raise MoveFailed(complaint)
        place.run(OPENCODE_IMPORT_SCRIPT, arrival, directory, *family)
