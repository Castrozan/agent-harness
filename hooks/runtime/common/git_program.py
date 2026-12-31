from __future__ import annotations

import os

APPLE_GIT_LAUNCHER = "/usr/bin/git"
APPLE_GIT = "/Library/Developer/CommandLineTools/usr/bin/git"


def git_program() -> str:
    for directory in os.environ.get("PATH", os.defpath).split(os.pathsep):
        candidate = os.path.join(directory, "git")
        if directory and os.access(candidate, os.X_OK):
            return _without_apple_launcher(candidate)
    return "git"


def _without_apple_launcher(program: str) -> str:
    if program == APPLE_GIT_LAUNCHER and os.access(APPLE_GIT, os.X_OK):
        return APPLE_GIT
    return program
