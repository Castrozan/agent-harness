from __future__ import annotations

import os

from direct_program import DirectProgram
from git_program import git_program
from watched_working_trees import watched_dirty_entries
from working_tree_changes import read_observations, write_observations
from working_tree_dirt import git_directory_of, is_working_tree, with_submodules

OBSERVATIONS_NAME = "status-line-branches"
STATUS_TIMEOUT_SECONDS = 10
NO_PATH = ".git/no-path"
NO_BRANCH = {"branch": "", "upstream": "", "ahead": 0, "behind": 0}
BRANCH_ARGUMENTS = (
    "status",
    "--porcelain=v2",
    "--branch",
    "--untracked-files=no",
    "--ignore-submodules=all",
    "--",
    NO_PATH,
)


def git_state_of(directory: str) -> dict | None:
    working_tree = _enclosing_working_tree(os.path.realpath(directory))
    if working_tree is None:
        return None
    entries_by_tree = watched_dirty_entries(
        with_submodules(working_tree), starts_monitors=False
    )
    return {
        **_branch_of(working_tree),
        "working_tree": working_tree,
        "dirty": any(
            not entry.startswith("??")
            for entries in entries_by_tree.values()
            for entry in entries or ()
        ),
    }


def _branch_of(working_tree: str) -> dict:
    remembered = read_observations(OBSERVATIONS_NAME)
    known = remembered.get(working_tree, {"branch": NO_BRANCH, "refs": []})
    refs = _refs_state(working_tree, known["branch"])
    if known["refs"] == refs:
        return known["branch"]
    branch = _read_branch(working_tree)
    if branch is None:
        return NO_BRANCH
    observation = {"branch": branch, "refs": refs}
    write_observations(OBSERVATIONS_NAME, {**remembered, working_tree: observation})
    return branch


def shared_git_directory_of(working_tree: str) -> str:
    git_directory = git_directory_of(working_tree)
    try:
        with open(os.path.join(git_directory, "commondir")) as pointer:
            return os.path.normpath(os.path.join(git_directory, pointer.read().strip()))
    except OSError:
        return git_directory


def _enclosing_working_tree(directory: str) -> str | None:
    while not is_working_tree(directory):
        parent = os.path.dirname(directory)
        if parent == directory:
            return None
        directory = parent
    return directory


def _refs_state(working_tree: str, branch: dict) -> list:
    git_directory = git_directory_of(working_tree)
    shared = shared_git_directory_of(working_tree)
    paths = [os.path.join(git_directory, name) for name in ("HEAD", "logs/HEAD")]
    paths += [os.path.join(shared, name) for name in ("packed-refs", "config")]
    if branch["upstream"]:
        paths.append(os.path.join(shared, "refs/remotes", branch["upstream"]))
    return [_modified_at(path) for path in paths]


def _modified_at(path: str) -> int | None:
    try:
        return os.stat(path).st_mtime_ns
    except OSError:
        return None


def _read_branch(working_tree: str) -> dict | None:
    exit_status, output, _ = DirectProgram(
        [git_program(), "--no-optional-locks", "-C", working_tree, *BRANCH_ARGUMENTS]
    ).finish(STATUS_TIMEOUT_SECONDS)
    if exit_status != 0:
        return None
    headers = dict(
        line.removeprefix("# branch.").split(" ", 1)
        for line in output.splitlines()
        if line.startswith("# branch.")
    )
    ahead, _, behind = headers.get("ab", "+0 -0").partition(" ")
    branch = headers.get("head", "")
    return {
        "branch": "" if branch == "(detached)" else branch,
        "upstream": headers.get("upstream", "") if "ab" in headers else "",
        "ahead": int(ahead),
        "behind": -int(behind),
    }
