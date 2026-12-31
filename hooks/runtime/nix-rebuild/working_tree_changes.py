from __future__ import annotations

import json
import os
import time

from file_monitor_client import (
    EVERYTHING_CHANGED,
    ask_for_changes,
    can_monitor,
    read_changes,
    start_monitor,
)
from hook_state_directory import hook_state_directory
from working_tree_dirt import git_directory_of

GIT_STATE_FILES = ("index", "HEAD", "logs/HEAD")
START_RETRY_SECONDS = 300


class WorkingTreeChanges:
    def __init__(
        self, working_trees: list[str], remembered: dict, starts_monitors: bool = True
    ):
        self.remembered = remembered
        self.starts_monitors = starts_monitors
        self.observations = {}
        self.changed_trees = []
        git_directories = {tree: git_directory_of(tree) for tree in working_trees}
        questions = {
            tree: ask_for_changes(directory, self._remembered(tree).get("token"))
            if can_monitor(directory)
            else None
            for tree, directory in git_directories.items()
        }
        for tree, question in questions.items():
            nested_trees = [
                other for other in working_trees if other.startswith(tree + os.sep)
            ]
            git_state = [
                git_files_state(git_directories[known])
                for known in (tree, *nested_trees)
            ]
            answer = read_changes(question) if question else None
            if answer is None:
                self._start_monitor_when_due(tree, git_directories[tree])
                self.changed_trees.append(tree)
                continue
            token, paths = answer
            if git_state != self._remembered(tree).get("git_state") or _has_own_change(
                tree, paths, nested_trees
            ):
                self.changed_trees.append(tree)
            self.observations[tree] = {"token": token, "git_state": git_state}

    def _remembered(self, tree: str) -> dict:
        return self.remembered.get(tree, {})

    def _start_monitor_when_due(self, tree: str, git_directory: str) -> None:
        if not self.starts_monitors or not can_monitor(git_directory):
            return
        started_at = self._remembered(tree).get("started_at", 0)
        if time.time() - started_at > START_RETRY_SECONDS:
            start_monitor(tree)
            started_at = time.time()
        self.observations[tree] = {"started_at": started_at}


def _has_own_change(tree: str, paths: list[str], nested_trees: list[str]) -> bool:
    nested_paths = [os.path.relpath(nested, tree) for nested in nested_trees]
    return any(
        path == EVERYTHING_CHANGED
        or not any(
            path.rstrip("/") == nested or path.startswith(nested + "/")
            for nested in nested_paths
        )
        for path in paths
    )


def git_files_state(git_directory: str) -> list:
    return [_file_state(os.path.join(git_directory, name)) for name in GIT_STATE_FILES]


def _file_state(path: str) -> list | None:
    try:
        state = os.stat(path)
    except OSError:
        return None
    return [state.st_ino, state.st_size, state.st_mtime_ns]


def read_observations(name: str) -> dict:
    try:
        with open(_observations_path(name)) as observations:
            return json.load(observations)
    except (OSError, ValueError):
        return {}


def write_observations(name: str, observations: dict) -> None:
    path = _observations_path(name)
    replacement_path = f"{path}.{os.getpid()}"
    with open(replacement_path, "w") as replacement:
        json.dump(observations, replacement)
    os.replace(replacement_path, path)


def _observations_path(name: str) -> str:
    return os.path.join(hook_state_directory(), f"{name}.json")
