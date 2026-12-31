from __future__ import annotations

import subprocess
from pathlib import Path

from git_program import git_program

GIT_TIMEOUT_SECONDS = 5


def run_git(directory: Path, *arguments: str) -> subprocess.CompletedProcess[bytes]:
    return subprocess.run(
        [git_program(), "-C", str(directory), *arguments],
        capture_output=True,
        timeout=GIT_TIMEOUT_SECONDS,
    )


def git_output(directory: Path, *arguments: str) -> bytes:
    return run_git(directory, *arguments).stdout


def committed_contents(file_path: Path) -> bytes:
    committed = run_git(file_path.parent, "show", f"HEAD:./{file_path.name}")
    return committed.stdout if committed.returncode == 0 else b""
