from __future__ import annotations

import os
import re
import subprocess
from pathlib import Path

PATH_WORD = re.compile(
    r"[\w.@~+-]*(?:/[\w.@+-]+)+/?|[\w.@+-]+\.[A-Za-z]\w{0,7}\b|[\w.@+-]+/"
)
FOLDER_WORD = re.compile(r"\b([\w.-]+)[`'\"]? (?:folder|directory)\b")
SECRET = re.compile(
    r"(^|[._-])(env|secrets?|credentials?|tokens?|password|passwd|pem|key|age|p12|netrc|id_[a-z0-9]+)($|[._-])",
    re.I,
)
SKIPPED_FOLDERS = {
    ".git",
    "node_modules",
    "target",
    "dist",
    "result",
    ".venv",
    "__pycache__",
}
MOST_PATHS = 6
GIT_SECONDS = 0.5


def is_worth_describing(path: Path, folder: Path) -> bool:
    home = Path.home()
    if path in (home, home / ".claude", folder) or SKIPPED_FOLDERS & set(path.parts):
        return False
    return (
        path.is_relative_to(home) or path.is_relative_to(folder) or len(path.parts) > 4
    )


def list_files(folder: Path, *kind: str) -> list[str]:
    try:
        listing = subprocess.run(
            ["git", "ls-files", "-z", *kind],
            cwd=folder,
            capture_output=True,
            text=True,
            timeout=GIT_SECONDS,
        )
    except (OSError, subprocess.TimeoutExpired):
        return []
    return [name for name in listing.stdout.split("\0") if name]


def tracked_files(folder: Path) -> list[str]:
    return [
        *list_files(folder, "--cached", "--recurse-submodules"),
        *list_files(folder, "--others", "--exclude-standard"),
    ]


def only_tracked_match(word: str, folder: Path, tracked: list[str]) -> Path | None:
    matches = [name for name in tracked if name == word or name.endswith("/" + word)]
    return folder / matches[0] if len(matches) == 1 else None


def named_paths(prompt: str, folder: Path) -> list[Path]:
    words = [
        match.group(0).rstrip(".,:;") for match in PATH_WORD.finditer(prompt)
    ] + FOLDER_WORD.findall(prompt)
    found: list[Path] = []
    tracked: list[str] | None = None
    for word in dict.fromkeys(words):
        if word.startswith(("//", "http")) or len(found) == MOST_PATHS:
            continue
        path = Path(os.path.expanduser(word))
        path = path if path.is_absolute() else folder / path
        try:
            if not path.exists() and not Path(word).is_absolute() and Path(word).suffix:
                tracked = tracked_files(folder) if tracked is None else tracked
                path = (
                    only_tracked_match(word.removeprefix("./"), folder, tracked) or path
                )
            if (
                path.exists()
                and path not in found
                and is_worth_describing(path.resolve(), folder.resolve())
            ):
                found.append(path)
        except OSError:
            continue
    return found
