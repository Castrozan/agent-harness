from __future__ import annotations

import os


def check_environment() -> dict:
    env = {}

    if os.environ.get("IN_NIX_SHELL"):
        env["nix_shell"] = os.environ.get("name", "active")

    if os.environ.get("DIRENV_DIR"):
        env["direnv"] = "active"

    if os.environ.get("VIRTUAL_ENV"):
        env["venv"] = os.path.basename(os.environ["VIRTUAL_ENV"])

    return env
