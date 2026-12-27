from __future__ import annotations

import json
import os
from collections import namedtuple

from unreplayed_writes import remember_unreplayed_write, take_unreplayed_writes

SURFACE_FILE_NAME = "replay.json"


ChangedSurfaces = namedtuple("ChangedSurfaces", "repository names paths")


def _repository_of(path: str) -> str | None:
    directory = os.path.dirname(path)
    while directory != os.path.dirname(directory):
        if os.path.exists(os.path.join(directory, ".git")):
            return directory
        directory = os.path.dirname(directory)
    return None


def _declared_surfaces(repository: str) -> list[dict]:
    try:
        with open(os.path.join(repository, SURFACE_FILE_NAME)) as surface_file:
            return json.load(surface_file)["surfaces"]
    except (OSError, ValueError, KeyError):
        return []


def _belongs_to(relative_path: str, surface: dict) -> bool:
    return any(
        relative_path == path or relative_path.startswith(path + "/")
        for path in surface["paths"]
    )


def take_changed_surfaces(session_id: str) -> list[ChangedSurfaces]:
    paths_by_repository: dict[str, list[str]] = {}
    for path in take_unreplayed_writes(session_id):
        repository = _repository_of(path)
        if repository:
            paths_by_repository.setdefault(repository, []).append(path)
    changed = []
    for repository, paths in paths_by_repository.items():
        surfaces = _declared_surfaces(repository)
        names = [
            surface["name"]
            for surface in surfaces
            if any(
                _belongs_to(os.path.relpath(path, repository), surface)
                for path in paths
            )
        ]
        if names:
            changed.append(ChangedSurfaces(repository, names, paths))
    return changed


def keep_uncommitted_writes(session_id: str, changed: ChangedSurfaces) -> None:
    import subprocess

    status = subprocess.run(
        ["git", "status", "--porcelain", "--", *changed.paths],
        cwd=changed.repository,
        capture_output=True,
        text=True,
    )
    if status.stdout.strip():
        for path in changed.paths:
            remember_unreplayed_write(session_id, path)
