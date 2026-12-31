from __future__ import annotations

import os
import re
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

from .move_place import SSH_COMMAND, MoveFailed, Place

KEPT_IGNORED_DIRECTORY = ".deep-work"
LISTED_IGNORED_ENTRIES = 12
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
CREATE_SCRIPT = """
set -e
destination=$1 url=$2 origin=$3
mkdir -p "$(dirname "$destination")"
if [ -n "$url" ]; then
    GIT_SSH_COMMAND="ssh -o BatchMode=yes" git clone -q "$url" "$destination"
else
    git init -q "$destination"
fi
if [ -n "$origin" ]; then
    git -C "$destination" remote set-url origin "$origin" 2>/dev/null ||
        git -C "$destination" remote add origin "$origin"
elif [ -n "$url" ]; then
    git -C "$destination" remote remove origin
fi
"""
CHECK_OUT_SCRIPT = """
set -e
cd "$1"
head=$2 snapshot=$3 branch=$4 reference=$5
if [ -n "$branch" ]; then
    git checkout -q -B "$branch" "$head"
    git branch -q --set-upstream-to="origin/$branch" 2>/dev/null || true
else
    git checkout -q --detach "$head"
fi
if [ "$snapshot" != "$head" ]; then
    patch=$(mktemp)
    git diff --binary --ignore-submodules=all "$head" "$snapshot" >"$patch"
    [ ! -s "$patch" ] || git apply --whitespace=nowarn "$patch"
    rm -f "$patch"
fi
git update-ref -d "$reference"
if [ -f .gitmodules ]; then
    GIT_SSH_COMMAND="ssh -o BatchMode=yes" git submodule --quiet update --init --recursive
fi
"""


@dataclass(frozen=True)
class DirectoryState:
    kind: str
    root: str = ""
    identity: str = ""


def _git(repository: str, *arguments: str, environment: dict | None = None) -> str:
    completed = subprocess.run(
        ["git", "-C", repository, *arguments],
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        check=False,
        env={**os.environ, **(environment or {})},
    )
    if completed.returncode != 0:
        raise MoveFailed(
            f"git {arguments[0]} in {repository} failed: {completed.stderr.strip()}"
        )
    return completed.stdout.rstrip("\n")


def _git_or_empty(repository: str, *arguments: str) -> str:
    try:
        return _git(repository, *arguments)
    except MoveFailed:
        return ""


def _repository_identity(origin: str) -> str:
    without_scheme = re.sub(r"^[a-z+]+://", "", origin)
    without_user = re.sub(r"^[^@/]+@", "", without_scheme)
    return re.sub(r"\.git/?$", "", without_user.replace(":", "/")).lower()


def inspect_directory(place: Place, directory: str) -> DirectoryState:
    lines = place.run(INSPECT_SCRIPT, directory).split("\n")
    if lines[0] == "repository":
        return DirectoryState("repository", lines[1], _repository_identity(lines[2]))
    return DirectoryState(lines[0])


def _path_under(root: str, directory: str) -> str:
    relative = os.path.relpath(os.path.realpath(directory), os.path.realpath(root))
    return "" if relative == "." else relative


def _joined(root: str, relative: str) -> str:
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
    inside = _path_under(source.root, directory)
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
        return _joined(checkouts[0], inside)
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


def _snapshot(repository: str, session_identifier: str) -> tuple[str, str]:
    head = _git(repository, "rev-parse", "HEAD")
    with tempfile.TemporaryDirectory() as temporary_directory:
        index = Path(temporary_directory) / "index"
        environment = {"GIT_INDEX_FILE": str(index)}
        _git(repository, "read-tree", "HEAD", environment=environment)
        _git(repository, "add", "-A", environment=environment)
        tree = _git(repository, "write-tree", environment=environment)
    if tree == _git(repository, "rev-parse", "HEAD^{tree}"):
        return head, head
    message = f"Uncommitted work carried by session {session_identifier}"
    return head, _git(repository, "commit-tree", tree, "-p", head, "-m", message)


def _push(repository: str, place: Place, destination: str, commit: str, name: str):
    _git(
        repository,
        "push",
        "--quiet",
        "--no-verify",
        "--recurse-submodules=no",
        place.git_address(destination),
        f"+{commit}:{name}",
        environment={"GIT_SSH_COMMAND": " ".join(SSH_COMMAND)},
    )


def _submodules_with_unpushed_work(repository: str) -> list[str]:
    paths = []
    for line in _git_or_empty(
        repository, "submodule", "status", "--recursive"
    ).splitlines():
        if line.startswith("-"):
            continue
        path = line[1:].split(" ", 1)[1].rsplit(" (", 1)[0]
        submodule = f"{repository}/{path}"
        if _git(submodule, "status", "--porcelain") or not _git(
            submodule, "branch", "-r", "--contains", "HEAD"
        ):
            paths.append(path)
    return paths


def _clone_one(
    repository: str,
    place: Place,
    destination: str,
    session_identifier: str,
    create: bool,
) -> None:
    head, snapshot = _snapshot(repository, session_identifier)
    origin = _git_or_empty(repository, "remote", "get-url", "origin")
    if create:
        url = repository if place.host is None else origin
        place.run(CREATE_SCRIPT, destination, url, origin)
    reference = f"refs/agent-session/{session_identifier}"
    _push(repository, place, destination, snapshot, reference)
    branch = _git_or_empty(repository, "symbolic-ref", "--short", "HEAD")
    place.run(CHECK_OUT_SCRIPT, destination, head, snapshot, branch, reference)


def _clone(
    source_root: str, place: Place, destination: str, session_identifier: str
) -> list[str]:
    submodules = _submodules_with_unpushed_work(source_root)
    notes = [
        f"{destination} is a new checkout on the same commit and branch, with every "
        f"uncommitted change of {source_root}, which still holds its own copy of them."
    ]
    try:
        _clone_one(source_root, place, destination, session_identifier, True)
    except MoveFailed as failure:
        if not submodules or "submodule" not in str(failure):
            raise
        notes.append(f"Some submodules did not check out: {failure}")
    for path in submodules:
        _clone_one(
            f"{source_root}/{path}",
            place,
            f"{destination}/{path}",
            session_identifier,
            False,
        )
    return notes


def _reference(
    source_root: str, place: Place, target_root: str, session_identifier: str
) -> list[str]:
    reference = f"refs/agent-session/{session_identifier}"
    notes = []
    submodules = _submodules_with_unpushed_work(source_root)
    for path in ["", *submodules]:
        repository = _joined(source_root, path)
        target = _joined(target_root, path)
        head, snapshot = _snapshot(repository, session_identifier)
        unpushed = not _git_or_empty(repository, "branch", "-r", "--contains", head)
        if snapshot == head and not unpushed:
            continue
        if (
            path
            and os.path.realpath(inspect_directory(place, target).root or "/")
            != os.path.realpath(target)
            and place.host is None
        ):
            notes.append(f"{target} is not checked out, so {repository} stayed behind.")
            continue
        _push(repository, place, target, snapshot, reference)
        notes.append(
            f"{target} was already there and was left as it is. The commits and "
            f"uncommitted changes of {repository} are in it as {reference}: list them "
            f"with `git diff --stat HEAD...{reference}`, take only your own files with "
            f"`git checkout {reference} -- PATH`, then delete the reference."
        )
    if not notes:
        notes.append(
            f"{target_root} was already there and was left as it is; {source_root} had "
            "nothing uncommitted or unpushed."
        )
    return notes


def _ignored_entries_left(source_root: str) -> list[str]:
    listed = _git(
        source_root,
        "ls-files",
        "--others",
        "--ignored",
        "--exclude-standard",
        "--directory",
    ).splitlines()
    return [
        entry for entry in listed if entry.split("/")[0] != KEPT_IGNORED_DIRECTORY
    ]


def ignored_work_directory(source: DirectoryState) -> Path | None:
    directory = Path(source.root or "/nonexistent") / KEPT_IGNORED_DIRECTORY
    return directory if directory.is_dir() else None


def _carry_ignored_work(
    directory: Path, place: Place, target_root: str
) -> list[str]:
    destination = f"{target_root}/{KEPT_IGNORED_DIRECTORY}"
    present = place.run('ls -A "$1" 2>/dev/null || true', destination).splitlines()
    names = sorted(entry.name for entry in directory.iterdir())
    missing = [name for name in names if name not in present]
    if missing:
        complaint = place.send(str(directory), missing, destination)
        if complaint:
            raise MoveFailed(f"copying {directory} failed: {complaint}")
    skipped = [name for name in names if name in present]
    if skipped:
        return [
            f"{destination} already had {', '.join(skipped)}, left as they are there."
        ]
    return []


def carry_project(
    way: str,
    source: DirectoryState,
    directory: str,
    place: Place,
    target_root: str,
    session_identifier: str,
    with_ignored_work: bool,
) -> list[str]:
    if way == "stay":
        return [f"{directory} stayed where it is; only the conversation moved."]
    if way == "copy":
        complaint = place.send(directory, ["."], target_root)
        if complaint:
            raise MoveFailed(f"copying {directory} failed: {complaint}")
        return [f"{target_root} is a copy of {directory}, which is still there."]
    carry = _clone if way == "clone" else _reference
    notes = carry(source.root, place, target_root, session_identifier)
    ignored_work = ignored_work_directory(source)
    if ignored_work and with_ignored_work:
        notes += _carry_ignored_work(ignored_work, place, target_root)
    left = _ignored_entries_left(source.root) if way == "clone" else []
    if left:
        shown = ", ".join(left[:LISTED_IGNORED_ENTRIES])
        more = len(left) - LISTED_IGNORED_ENTRIES
        notes.append(
            f"Ignored files stayed in {source.root}: {shown}"
            + (f" and {more} more." if more > 0 else ".")
        )
    return notes
