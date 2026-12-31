from __future__ import annotations

import os
import re
from dataclasses import dataclass

from .move_place import MoveFailed, Place

INSPECT_SCRIPT = """
directory=$1
if [ -L "$directory" ] || [ -d "$directory" ]; then
    cd "$directory" || exit 1
    if [ -z "$(ls -A)" ]; then echo empty; exit; fi
    if root=$(git rev-parse --show-toplevel 2>/dev/null); then
        echo repository
        echo "$root"
        git remote get-url origin 2>/dev/null || git rev-list --max-parents=0 HEAD | tail -1
        exit
    fi
    echo directory
elif [ -e "$directory" ]; then echo file
else echo empty
fi
"""
FIND_REPOSITORIES_SCRIPT = """
for base in "$HOME/repo" "$HOME/.dotfiles"; do
    [ -d "$base" ] || continue
    find "$base" -maxdepth 4 -name .git -type d -prune 2>/dev/null
done | while read -r git_directory; do
    origin=$(git --git-dir="$git_directory" config remote.origin.url) || continue
    printf '%s\\t%s\\n' "$origin" "${git_directory%/.git}"
done
"""


@dataclass(frozen=True)
class DirectoryState:
    kind: str
    root: str = ""
    identity: str = ""


def _repository_identity(origin: str) -> str:
    without_scheme = re.sub(r"^[a-z+]+://", "", origin)
    without_user = re.sub(r"^[^@/]+@", "", without_scheme)
    return re.sub(r"\.git/?$", "", without_user.replace(":", "/")).lower()


def inspect_directory(place: Place, directory: str) -> DirectoryState:
    lines = place.run(INSPECT_SCRIPT, directory).split("\n")
    if lines[0] == "repository":
        return DirectoryState("repository", lines[1], _repository_identity(lines[2]))
    return DirectoryState(lines[0])


def path_under(root: str, directory: str) -> str:
    relative = os.path.relpath(os.path.realpath(directory), os.path.realpath(root))
    return "" if relative == "." else relative


def joined(root: str, relative: str) -> str:
    return f"{root}/{relative}" if relative else root


def matching_directory(
    source: DirectoryState, directory: str, home: str, place: Place
) -> str:
    if directory != home and not directory.startswith(f"{home}/"):
        raise MoveFailed(
            f"{directory} is outside the home directory, so name where it goes: "
            f"agent-session move {place.host}:DIR"
        )
    same_path = place.home + directory[len(home) :]
    if source.kind != "repository":
        return same_path
    state = inspect_directory(place, same_path)
    if state.kind == "repository" and state.identity == source.identity:
        return same_path
    inside = path_under(source.root, directory)
    checkouts = []
    for line in place.run(FIND_REPOSITORIES_SCRIPT).splitlines():
        origin, _, root = line.partition("\t")
        if _repository_identity(origin) == source.identity:
            checkouts.append(root)
    if len(checkouts) > 1:
        raise MoveFailed(
            f"{place.host} has several checkouts of this repository; choose one with "
            f"agent-session move {place.host}:DIR: {', '.join(checkouts)}"
        )
    if checkouts:
        return joined(checkouts[0], inside)
    if state.kind != "empty":
        raise MoveFailed(
            f"{same_path} on {place.host} holds something else; name where the "
            f"repository goes with agent-session move {place.host}:DIR"
        )
    return same_path


def how_the_project_travels(
    source: DirectoryState, directory: str, home: str, target: DirectoryState
) -> str:
    if target.kind == "file":
        raise MoveFailed("the destination is a file, not a directory")
    if target.kind == "empty":
        if source.kind == "repository":
            return "clone"
        if os.path.realpath(directory) == os.path.realpath(home):
            raise MoveFailed(
                "the session runs in the home directory, which is never copied; "
                "name a directory that exists"
            )
        return "copy"
    if (
        source.kind == "repository"
        and target.kind == "repository"
        and source.identity == target.identity
    ):
        return "reference"
    return "stay"
