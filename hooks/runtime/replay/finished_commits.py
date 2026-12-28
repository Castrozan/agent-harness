from __future__ import annotations

import glob
import json
import os
import re
import subprocess
import time

from session_scoped_path_ledger import (
    append_path_to_session_ledger,
    read_and_clear_session_ledger,
    read_session_ledger,
    session_ledger_path,
)

FINISHED_COMMIT_LEDGER_NAME = "finished-commit"
BACKGROUND_COMMIT_LEDGER_NAME = "background-commit"
BACKGROUND_COMMIT_LIFETIME_SECONDS = 60 * 60
TRANSCRIPTS = "~/.claude/projects/*"
COMMITTING_COMMAND = re.compile(r"\bgit\b[^\n;&|]*\bcommit\b")
SURFACE_FILE_NAME = "replay.json"
UNREQUESTED_CHANGES = "unrequested-changes"
MOST_COMMITS_READ = 30
NAMED_PATH_PATTERN = re.compile(r"[^\s\"'=;&|()<>]*/[^\s\"'=;&|()<>]*|~")


def _git(directory: str, *arguments: str) -> str:
    completed = subprocess.run(
        ["git", *arguments], cwd=directory, capture_output=True, text=True
    )
    return completed.stdout.strip("\n") if completed.returncode == 0 else ""


def enclosing_working_tree(path: str) -> str | None:
    candidate = os.path.realpath(path)
    while not os.path.exists(os.path.join(candidate, ".git")):
        parent = os.path.dirname(candidate)
        if parent == candidate:
            return None
        candidate = parent
    return candidate


def _is_read_for_unrequested_changes(working_tree: str) -> bool:
    try:
        with open(os.path.join(working_tree, SURFACE_FILE_NAME)) as surface_file:
            declared = surface_file.read()
    except OSError:
        declared = _git(working_tree, "show", f"origin/HEAD:{SURFACE_FILE_NAME}")
    try:
        surfaces = json.loads(declared)["surfaces"]
        return any(surface.get("kind") == UNREQUESTED_CHANGES for surface in surfaces)
    except (ValueError, KeyError, AttributeError, TypeError):
        return False


def paths_named_in(command: str, directory: str) -> list[str]:
    words = [os.path.expanduser(word) for word in NAMED_PATH_PATTERN.findall(command)]
    folders = [directory] + [
        word for word in words if os.path.isabs(word) and os.path.isdir(word)
    ]
    named = [os.path.join(folder, word) for folder in folders for word in words]
    return [path for path in dict.fromkeys(named) if os.path.exists(path)]


def _working_trees_reached_by(command: str, directory: str) -> list[str]:
    working_trees = dict.fromkeys(
        enclosing_working_tree(path)
        for path in [directory, *paths_named_in(command, directory)]
    )
    return [
        tree
        for tree in working_trees
        if tree is not None and _is_read_for_unrequested_changes(tree)
    ]


def _commits_made_by(
    session_id: str, command: str, working_tree: str, since: float
) -> list[tuple[str, str]]:
    from shell_command_windows import author_of_change, open_windows

    entries = _git(
        working_tree,
        "log",
        "--walk-reflogs",
        "--no-merges",
        f"--max-count={MOST_COMMITS_READ}",
        f"--since={int(since)}",
        "--format=%H%x09%P%x09%ct%x09%gs",
    ).splitlines()
    windows = open_windows()
    named = []
    likely = []
    for entry in reversed(entries):
        commit, parent, committed_at, action = entry.split("\t", 3)
        if not parent or not action.startswith("commit"):
            continue
        if action.partition(": ")[2] in command:
            named.append((commit, parent))
        elif author_of_change(float(committed_at), windows) in (None, session_id):
            likely.append((commit, parent))
    return named or likely


def _main_working_tree(working_tree: str) -> str:
    common_directory = _git(
        working_tree, "rev-parse", "--path-format=absolute", "--git-common-dir"
    )
    if os.path.basename(common_directory) == ".git":
        return os.path.dirname(common_directory)
    submodule_tree = _git(
        working_tree,
        "config",
        "--file",
        os.path.join(common_directory, "config"),
        "core.worktree",
    )
    return os.path.normpath(os.path.join(common_directory, submodule_tree))


def remember_finished_commits(
    session_id: str, command: str, directory: str, since: float
) -> None:
    for working_tree in _working_trees_reached_by(command, directory):
        repository = _main_working_tree(working_tree)
        for commit, parent in _commits_made_by(
            session_id, command, working_tree, since
        ):
            append_path_to_session_ledger(
                FINISHED_COMMIT_LEDGER_NAME,
                session_id,
                json.dumps(
                    [working_tree, parent, repository, commit]
                ),
            )


def remember_edit_commit(session_id: str, working_tree: str, path: str) -> None:
    if not _is_read_for_unrequested_changes(working_tree):
        return
    made = _git(working_tree, "log", "-1", "--format=%H%x09%P", "--", path)
    commit, _, parent = made.partition("\t")
    if parent:
        append_path_to_session_ledger(
            FINISHED_COMMIT_LEDGER_NAME,
            session_id,
            json.dumps(
                [working_tree, parent, _main_working_tree(working_tree), commit]
            ),
        )


def await_background_commits(
    session_id: str, command: str, directory: str, started_at: float, task_id: str
) -> None:
    if not COMMITTING_COMMAND.search(command):
        return
    append_path_to_session_ledger(
        BACKGROUND_COMMIT_LEDGER_NAME,
        session_id,
        json.dumps([command, directory, started_at, started_at, task_id]),
    )


def remember_background_commits(session_id: str, hook_input: dict) -> None:
    waiting = read_and_clear_session_ledger(BACKGROUND_COMMIT_LEDGER_NAME, session_id)
    for line in waiting:
        command, directory, started_at, searched_at, task_id = json.loads(line)
        now = time.time()
        remember_finished_commits(session_id, command, directory, searched_at)
        if _still_runs(task_id, started_at, now, hook_input):
            append_path_to_session_ledger(
                BACKGROUND_COMMIT_LEDGER_NAME,
                session_id,
                json.dumps([command, directory, started_at, now, task_id]),
            )


def _still_runs(task_id: str, started_at: float, now: float, hook_input: dict) -> bool:
    tasks = hook_input.get("background_tasks")
    if not task_id or tasks is None:
        return now - started_at < BACKGROUND_COMMIT_LIFETIME_SECONDS
    return any(
        task.get("id") == task_id and task.get("status") == "running" for task in tasks
    )


def take_finished_commits(session_id: str) -> dict[str, list[str]]:
    kept = {}
    for line in read_and_clear_session_ledger(FINISHED_COMMIT_LEDGER_NAME, session_id):
        working_tree, parent, repository, commit = json.loads(line)
        kept.pop((working_tree, parent), None)
        kept[working_tree, parent] = (repository, commit)
    commits_by_repository: dict[str, list[str]] = {}
    for repository, commit in kept.values():
        commits_by_repository.setdefault(repository, []).append(commit)
    return commits_by_repository


def has_waiting_commits(session_id: str) -> bool:
    return any(
        read_session_ledger(name, session_id)
        for name in (FINISHED_COMMIT_LEDGER_NAME, BACKGROUND_COMMIT_LEDGER_NAME)
    )


def abandoned_transcripts(silent_seconds: int) -> dict[str, str]:
    abandoned = {}
    for name in (FINISHED_COMMIT_LEDGER_NAME, BACKGROUND_COMMIT_LEDGER_NAME):
        before, after = session_ledger_path(name, "*").split("*")
        for path in glob.glob(f"{glob.escape(before)}*{after}"):
            session_id = path[len(before) : -len(after)]
            transcripts = glob.glob(
                os.path.join(
                    os.path.expanduser(TRANSCRIPTS), f"{glob.escape(session_id)}.jsonl"
                )
            )
            if transcripts and _is_abandoned(
                transcripts[0], silent_seconds
            ):
                abandoned[session_id] = transcripts[0]
    return abandoned


def _is_abandoned(transcript: str, silent_seconds: int) -> bool:
    return time.time() - os.path.getmtime(transcript) > silent_seconds
