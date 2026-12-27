from __future__ import annotations

import fcntl
import json
import os
from contextlib import contextmanager

from hook_state_directory import hook_state_directory

NOBODY = ""


@contextmanager
def known_dirty_paths():
    registry_path = _registry_path()
    with open(f"{registry_path}.lock", "w") as registry_lock:
        fcntl.flock(registry_lock, fcntl.LOCK_EX)
        recorded = author_by_dirty_path()
        author_by_path = dict(recorded)
        yield author_by_path
        if author_by_path != recorded:
            _replace(registry_path, author_by_path)


def author_by_dirty_path() -> dict[str, str]:
    try:
        with open(_registry_path()) as registry:
            return json.load(registry)
    except (OSError, ValueError):
        return {}


def record_author(session_id: str, paths: list[str]) -> None:
    with known_dirty_paths() as author_by_path:
        for path in paths:
            author_by_path[os.path.realpath(path)] = session_id


def disown(paths: list[str]) -> None:
    record_author(NOBODY, paths)


def forget_paths(paths: list[str]) -> None:
    with known_dirty_paths() as author_by_path:
        for path in paths:
            author_by_path.pop(os.path.realpath(path), None)


def _registry_path() -> str:
    return os.path.join(hook_state_directory(), "known-dirty-dotfiles.json")


def _replace(registry_path: str, author_by_path: dict[str, str]) -> None:
    replacement_path = f"{registry_path}.new"
    with open(replacement_path, "w") as replacement:
        json.dump(author_by_path, replacement)
    os.replace(replacement_path, registry_path)
