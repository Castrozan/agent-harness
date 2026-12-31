from __future__ import annotations

import os
import re
import sys
import time

from git_program import git_program
from status_line_git_state import shared_git_directory_of

FETCH_INTERVAL_SECONDS = 60
FETCH_TIMEOUT_SECONDS = 10
LONGEST_MARKER_NAME = 180


def refresh_upstream_when_due(working_tree: str, branch: str) -> None:
    marker = _attempt_marker(working_tree, branch)
    try:
        if time.time() - os.stat(marker).st_mtime < FETCH_INTERVAL_SECONDS:
            return
    except FileNotFoundError:
        pass
    with open(marker, "w"):
        os.utime(marker)
    import subprocess

    subprocess.Popen(
        [os.environ["DOTFILES_HOOK_RUNNER"], "upstream_refresh", working_tree, branch],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )


def _attempt_marker(working_tree: str, branch: str) -> str:
    identity = f"{shared_git_directory_of(working_tree)}/{branch}"
    name = re.sub(r"[^A-Za-z0-9._-]", "_", identity)[-LONGEST_MARKER_NAME:]
    return os.path.join(
        os.environ.get("TMPDIR", "/tmp"), f"claude-statusline-upstream-fetch-{name}"
    )


def _fetch(working_tree: str, branch: str) -> None:
    import subprocess

    git = [git_program(), "--no-optional-locks", "-C", working_tree]
    remote, merge = (
        subprocess.run(
            [*git, "config", "--get", f"branch.{branch}.{key}"],
            capture_output=True,
            text=True,
        ).stdout.strip()
        for key in ("remote", "merge")
    )
    if not remote or not merge or remote == ".":
        return
    fetch = subprocess.Popen(
        [git_program(), "-C", working_tree, "fetch", "--quiet", remote, merge],
        env={
            **os.environ,
            "GIT_TERMINAL_PROMPT": "0",
            "GIT_SSH_COMMAND": "ssh -o BatchMode=yes -o ConnectTimeout=5",
        },
        start_new_session=True,
    )
    try:
        fetch.wait(timeout=FETCH_TIMEOUT_SECONDS)
    except subprocess.TimeoutExpired:
        os.killpg(fetch.pid, 15)


if __name__ == "__main__":
    _fetch(sys.argv[1], sys.argv[2])
