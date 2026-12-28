from __future__ import annotations

import json
import subprocess
from pathlib import Path

WELLKEPT_COMMAND = Path.home() / ".dotfiles/tools/wellkept/bin/wellkept.mjs"
WELLKEPT_TIMEOUT_SECONDS = 4


def run_wellkept(command: str, surface: str, hook_input: dict, *options: str) -> str:
    completed = subprocess.run(
        ["node", str(WELLKEPT_COMMAND), command, "--harness", surface, *options],
        input=json.dumps(hook_input),
        capture_output=True,
        text=True,
        check=True,
        timeout=WELLKEPT_TIMEOUT_SECONDS,
    )
    return completed.stdout
