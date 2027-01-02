from __future__ import annotations

import json
import os
import time

from file_monitor_client import (
    EVERYTHING_CHANGED,
    ask_for_changes,
    lost_a_folder,
    read_changes,
    restart_monitor,
    start_monitor,
)
from hook_state_directory import hook_state_directory
from working_tree_dirt import git_directory_of, with_submodules

FILES_A_COMMIT_MOVES = ("index", "HEAD", "logs/HEAD")
GIT_STATE_FILES = (*FILES_A_COMMIT_MOVES, "config", "info/exclude")
START_RETRY_SECONDS = 10


class WorkingTreeChanges:
    def __init__(
        self,
        working_trees: list[str],
        remembered: dict,
        starts_monitors: bool = True,
        asks_twice: bool = False,
    ):
        self.remembered = remembered
        self.starts_monitors = starts_monitors
        self.observations = {}
        self.changed_trees = []
        self.changed_paths = {}
        self.moved_trees = set()
        git_directories = {tree: git_directory_of(tree) for tree in working_trees}
        questions = {
            tree: ask_for_changes(directory, self._remembered(tree).get("token"))
            for tree, directory in git_directories.items()
        }
        for tree, question in questions.items():
            submodules = with_submodules(tree)[1:]
            git_state = [
                _git_state(git_directory_of(known)) for known in (tree, *submodules)
            ]
            answer = read_changes(question) if question else None
            if asks_twice and answer and not answer[1]:
                repeated = ask_for_changes(git_directories[tree], answer[0])
                answer = read_changes(repeated) if repeated else None
            if answer is None:
                self._start_monitor_when_due(tree)
                self.changed_trees.append(tree)
                continue
            token, paths = answer
            if lost_a_folder(tree, paths):
                restart_monitor(tree)
                self.changed_trees.append(tree)
                self.observations[tree] = {"started_at": time.time()}
                continue
            own_paths = _own_paths(tree, paths, submodules)
            known_state = self._remembered(tree).get("git_state")
            same_git_state = git_state == known_state
            if own_paths or not same_git_state:
                self.changed_trees.append(tree)
            if EVERYTHING_CHANGED not in own_paths and _only_commits_moved(
                known_state, git_state
            ):
                self.changed_paths[tree] = own_paths
                if not same_git_state:
                    self.moved_trees.add(tree)
            self.observations[tree] = {"token": token, "git_state": git_state}

    def _remembered(self, tree: str) -> dict:
        return self.remembered.get(tree, {})

    def _start_monitor_when_due(self, tree: str) -> None:
        if not self.starts_monitors:
            return
        started_at = self._remembered(tree).get("started_at", 0)
        if time.time() - started_at > START_RETRY_SECONDS:
            start_monitor(tree)
            started_at = time.time()
        self.observations[tree] = {"started_at": started_at}


def _own_paths(tree: str, paths: list[str], submodules: list[str]) -> list[str]:
    nested_paths = [os.path.relpath(nested, tree) for nested in submodules]
    return [
        path
        for path in paths
        if not any(
            path.rstrip("/") == nested or path.startswith(nested + "/")
            for nested in nested_paths
        )
    ]


def _only_commits_moved(known_state: list | None, git_state: list) -> bool:
    moved_by_commits = len(FILES_A_COMMIT_MOVES)
    return bool(known_state) and (
        [known_state[0][moved_by_commits:], *known_state[1:]]
        == [git_state[0][moved_by_commits:], *git_state[1:]]
    )


def _git_state(git_directory: str) -> list:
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
