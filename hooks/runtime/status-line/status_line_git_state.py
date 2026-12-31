from __future__ import annotations

import os
import subprocess

from git_program import git_program
from working_tree_changes import (
    WorkingTreeChanges,
    read_observations,
    write_observations,
)
from working_tree_dirt import git_directory_of, is_working_tree, with_submodules

OBSERVATIONS_NAME = "status-line-working-trees"
STATUS_TIMEOUT_SECONDS = 10
STATUS_ARGUMENTS = (
    "status",
    "--porcelain=v2",
    "--branch",
    "--untracked-files=no",
    "--ignore-submodules=dirty",
)


def git_state_of(directory: str) -> dict | None:
    working_tree = _enclosing_working_tree(os.path.realpath(directory))
    if working_tree is None:
        return None
    working_trees = with_submodules(working_tree)
    remembered = read_observations(OBSERVATIONS_NAME)
    changes = WorkingTreeChanges(working_trees, remembered, starts_monitors=False)
    fresh_trees = [
        tree
        for tree in working_trees
        if tree in changes.changed_trees or not _is_current(remembered.get(tree))
    ]
    statuses = {
        **{
            tree: remembered[tree]["status"]
            for tree in working_trees
            if tree not in fresh_trees
        },
        **_read_statuses(fresh_trees),
    }
    observations = {
        tree: {
            **observation,
            "status": statuses[tree],
            "refs": _refs_state(tree, statuses[tree]),
        }
        for tree, observation in changes.observations.items()
        if statuses[tree]["readable"]
    }
    if observations and (
        fresh_trees or observations != _known(remembered, observations)
    ):
        write_observations(OBSERVATIONS_NAME, {**remembered, **observations})
    return {
        **statuses[working_tree],
        "working_tree": working_tree,
        "dirty": any(status["dirty"] for status in statuses.values()),
    }


def shared_git_directory_of(working_tree: str) -> str:
    git_directory = git_directory_of(working_tree)
    try:
        with open(os.path.join(git_directory, "commondir")) as pointer:
            return os.path.normpath(os.path.join(git_directory, pointer.read().strip()))
    except OSError:
        return git_directory


def _known(remembered: dict, observations: dict) -> dict:
    return {tree: remembered.get(tree) for tree in observations}


def _is_current(observation: dict | None) -> bool:
    return (
        observation is not None
        and "status" in observation
        and observation["refs"]
        == _refs_state(observation["status"]["tree"], observation["status"])
    )


def _enclosing_working_tree(directory: str) -> str | None:
    while not is_working_tree(directory):
        parent = os.path.dirname(directory)
        if parent == directory:
            return None
        directory = parent
    return directory


def _refs_state(working_tree: str, status: dict) -> list:
    if not status["upstream"]:
        return []
    shared = shared_git_directory_of(working_tree)
    names = ("packed-refs", "config", os.path.join("refs/remotes", status["upstream"]))
    return [_modified_at(os.path.join(shared, name)) for name in names]


def _modified_at(path: str) -> int | None:
    try:
        return os.stat(path).st_mtime_ns
    except OSError:
        return None


def _read_statuses(working_trees: list[str]) -> dict:
    program = git_program()
    running = {
        tree: subprocess.Popen(
            [program, "--no-optional-locks", "-C", tree, *STATUS_ARGUMENTS],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
            errors="replace",
        )
        for tree in working_trees
    }
    statuses = {}
    for tree, process in running.items():
        output, _ = process.communicate(timeout=STATUS_TIMEOUT_SECONDS)
        statuses[tree] = {
            **_parsed_status(tree, output),
            "readable": process.returncode == 0,
        }
    return statuses


def _parsed_status(working_tree: str, output: str) -> dict:
    lines = output.splitlines()
    headers = dict(
        line.removeprefix("# branch.").split(" ", 1)
        for line in lines
        if line.startswith("# branch.")
    )
    ahead, _, behind = headers.get("ab", "+0 -0").partition(" ")
    branch = headers.get("head", "")
    return {
        "tree": working_tree,
        "branch": "" if branch == "(detached)" else branch,
        "upstream": headers.get("upstream", "") if "ab" in headers else "",
        "ahead": int(ahead),
        "behind": -int(behind),
        "dirty": any(not line.startswith("#") for line in lines),
    }
