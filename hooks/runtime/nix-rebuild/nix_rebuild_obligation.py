from __future__ import annotations

import os
import subprocess

from git_program import git_program
from nix_file_location import enclosing_dotfiles_repository

GIT_STATUS_TIMEOUT_SECONDS = 5


def paths_still_uncommitted(repository_path: str, file_paths: list[str]) -> list[str]:
    try:
        completed = subprocess.run(
            [
                git_program(),
                "--no-optional-locks",
                "-C",
                repository_path,
                "status",
                "--porcelain",
                "--",
                *file_paths,
            ],
            capture_output=True,
            text=True,
            timeout=GIT_STATUS_TIMEOUT_SECONDS,
        )
    except (OSError, subprocess.SubprocessError):
        return []
    if completed.returncode != 0:
        return []
    return [line[3:].strip() for line in completed.stdout.splitlines() if line.strip()]


def uncommitted_nix_files(changed_nix_files: list[str]) -> list[str]:
    existing_files = [path for path in changed_nix_files if os.path.exists(path)]
    if not existing_files:
        return []
    repository_path = enclosing_dotfiles_repository(existing_files[0])
    if repository_path is None:
        return []
    return paths_still_uncommitted(repository_path, existing_files)
