from __future__ import annotations

import json
import os

from committed_paths import head_of, paths_moved_by_commits
from file_monitor_client import EVERYTHING_CHANGED, MONITOR_FOLLOWS_FOLDERS
from working_tree_changes import WorkingTreeChanges
from working_tree_dirt import (
    dirty_entries_by_tree,
    git_directory_of,
    is_working_tree,
)

OBSERVATION_FILE = "agent-hooks-dirty-paths.json"
MOST_PATHS_ASKED_ABOUT = 100
IGNORE_RULES_FILE = ".gitignore"


def watched_dirty_entries(
    working_trees: list[str],
    asks_twice: bool = False,
    starts_monitors: bool = True,
) -> dict[str, list[str] | None]:
    remembered = {tree: _read_observation(tree) for tree in working_trees}
    changes = WorkingTreeChanges(
        working_trees, remembered, starts_monitors, asks_twice
    )
    heads = {tree: head_of(tree) for tree in changes.observations}
    moved_paths = paths_moved_by_commits(
        {
            tree: (remembered[tree].get("head"), heads[tree])
            for tree in changes.moved_trees
        }
    )
    kept = {}
    questions = {}
    for tree in working_trees:
        known_entries = remembered[tree].get("entries")
        changed_paths = changes.changed_paths.get(tree)
        if known_entries is None or changed_paths is None:
            continue
        if changed_paths and not MONITOR_FOLLOWS_FOLDERS:
            continue
        if tree in changes.moved_trees:
            if moved_paths[tree] is None:
                continue
            changed_paths = [
                *changed_paths,
                *moved_paths[tree],
                *(entry[3:] for entry in known_entries if entry[0] not in " ?"),
            ]
        asked_paths = _paths_to_ask_about(tree, changed_paths, known_entries)
        if asked_paths is None:
            continue
        kept[tree] = _entries_outside(asked_paths, known_entries)
        if asked_paths:
            questions[tree] = asked_paths
    entries_by_tree = {
        tree: kept[tree] + entries
        for tree, entries in dirty_entries_by_tree(questions).items()
        if entries is not None
    }
    for tree in kept:
        if tree not in questions:
            entries_by_tree[tree] = kept[tree]
    unsettled = {tree: [] for tree in working_trees if tree not in entries_by_tree}
    entries_by_tree.update(dirty_entries_by_tree(unsettled))
    for tree, observation in changes.observations.items():
        entries = entries_by_tree[tree]
        if "token" in observation and entries is not None:
            observation["entries"] = entries
            if heads[tree] == head_of(tree):
                observation["head"] = heads[tree]
        if observation != remembered[tree]:
            _write_observation(tree, observation)
    return entries_by_tree


def _paths_to_ask_about(
    working_tree: str, changed_paths: list[str], known_entries: list[str]
) -> list[str] | None:
    paths = set()
    repository_by_folder = {"": None}
    for changed_path in changed_paths:
        path = changed_path.rstrip("/")
        if (
            changed_path.startswith(EVERYTHING_CHANGED)
            or os.path.basename(path) == IGNORE_RULES_FILE
        ):
            return None
        path = path.partition("/.git/")[0].removesuffix("/.git")
        paths.add(_nested_repository(working_tree, path, repository_by_folder) or path)
    while len(paths) > MOST_PATHS_ASKED_ABOUT:
        folders = {os.path.dirname(path) or path for path in paths}
        if folders == paths:
            return None
        paths = folders
    nested_repositories = [
        entry[3:].rstrip("/") for entry in known_entries if entry.endswith("/")
    ]
    paths.update(
        nested
        for nested in nested_repositories
        if any(_comparable(path).startswith(_comparable(nested) + "/") for path in paths)
    )
    return sorted(paths)


def _nested_repository(
    working_tree: str, folder: str, repository_by_folder: dict[str, str | None]
) -> str | None:
    if folder not in repository_by_folder:
        outer_repository = _nested_repository(
            working_tree, os.path.dirname(folder), repository_by_folder
        )
        is_repository = is_working_tree(os.path.join(working_tree, folder))
        repository_by_folder[folder] = outer_repository or (
            folder if is_repository else None
        )
    return repository_by_folder[folder]


def _entries_outside(asked_paths: list[str], entries: list[str]) -> list[str]:
    asked = {_comparable(path) for path in asked_paths}
    return [
        entry
        for entry in entries
        if asked.isdisjoint(_self_and_folders(_comparable(entry[3:].rstrip("/"))))
    ]


def _self_and_folders(path: str) -> list[str]:
    places = [path]
    while path := os.path.dirname(path):
        places.append(path)
    return places


def _comparable(path: str) -> str:
    if path.isascii():
        return path
    import unicodedata

    return unicodedata.normalize("NFC", path)


def _observation_path(working_tree: str) -> str:
    return os.path.join(git_directory_of(working_tree), OBSERVATION_FILE)


def _read_observation(working_tree: str) -> dict:
    try:
        with open(_observation_path(working_tree)) as observation:
            return json.load(observation)
    except (OSError, ValueError):
        return {}


def _write_observation(working_tree: str, observation: dict) -> None:
    path = _observation_path(working_tree)
    replacement_path = f"{path}.{os.getpid()}"
    try:
        with open(replacement_path, "w") as replacement:
            json.dump(observation, replacement)
        os.replace(replacement_path, path)
    except OSError:
        return
