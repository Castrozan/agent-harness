from __future__ import annotations

import os
import re

from git_program import git_program

PERSONAL_REPOSITORY_OWNER = "castrozan"
PERSONAL_IDENTITY_NAME = "Castrozan"
PERSONAL_IDENTITY_EMAIL = "castro.lucas290@gmail.com"

DEFAULT_PROHIBITED_WORDS_FILE = os.path.join(
    os.path.expanduser("~"),
    ".dotfiles",
    "private-configuration",
    "agent-harness",
    "prohibited-words-guard",
    "prohibited-words.txt",
)
PRIVATE_REPOSITORIES_FILE_NAME = "private-repositories.txt"

_PERSONAL_REMOTE_PATTERN = re.compile(
    rf"[:/]{PERSONAL_REPOSITORY_OWNER}/(?P<repository>[^/]+?)(?:\.git)?/?$",
    re.IGNORECASE,
)


def resolve_prohibited_words_file() -> str:
    return os.environ.get("PROHIBITED_WORDS_FILE") or DEFAULT_PROHIBITED_WORDS_FILE


def _read_lowercase_entries(entries_file: str) -> list[str]:
    with open(entries_file, encoding="utf-8") as entries_file_handle:
        stripped_lines = [line.strip() for line in entries_file_handle]
    return [
        line.lower() for line in stripped_lines if line and not line.startswith("#")
    ]


def read_prohibited_words() -> list[str]:
    return _read_lowercase_entries(resolve_prohibited_words_file())


def read_private_repository_names() -> list[str]:
    private_repositories_file = os.path.join(
        os.path.dirname(resolve_prohibited_words_file()), PRIVATE_REPOSITORIES_FILE_NAME
    )
    try:
        return _read_lowercase_entries(private_repositories_file)
    except FileNotFoundError:
        return []


def find_prohibited_word(prohibited_words: list[str], text: str) -> str | None:
    lowered = text.lower()
    return next((word for word in prohibited_words if word in lowered), None)


def is_personal_remote(remote_url: str) -> bool:
    return _PERSONAL_REMOTE_PATTERN.search(remote_url) is not None


def is_public_personal_remote(remote_url: str) -> bool:
    remote_match = _PERSONAL_REMOTE_PATTERN.search(remote_url)
    return (
        remote_match is not None
        and remote_match["repository"].lower() not in read_private_repository_names()
    )


def _nearest_existing_directory(path: str) -> str:
    while not os.path.isdir(path):
        path = os.path.dirname(path) or os.curdir
    return path


def remote_urls_by_name(path: str) -> dict[str, str]:
    if not path:
        return {}
    import subprocess

    try:
        listing = subprocess.run(
            [
                git_program(),
                "-C",
                _nearest_existing_directory(path),
                "config",
                "--get-regexp",
                r"^remote\..*\.url$",
            ],
            capture_output=True,
            text=True,
            errors="replace",
            timeout=3,
            check=False,
        ).stdout
    except (OSError, subprocess.TimeoutExpired):
        return {}
    remotes = {}
    for line in listing.splitlines():
        key, _, remote_url = line.partition(" ")
        remotes[key.removeprefix("remote.").removesuffix(".url")] = remote_url
    return remotes


def path_is_in_personal_repository(path: str) -> bool:
    return any(map(is_personal_remote, remote_urls_by_name(path).values()))


def path_is_in_public_personal_repository(path: str) -> bool:
    return any(map(is_public_personal_remote, remote_urls_by_name(path).values()))
