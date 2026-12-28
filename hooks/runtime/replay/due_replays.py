from __future__ import annotations

from collections import namedtuple

from changed_surfaces import keep_uncommitted_writes, take_changed_surfaces
from finished_commits import remember_background_commits, take_finished_commits

DueReplay = namedtuple("DueReplay", "repository arguments")


def take_due_replays(hook_input: dict, transcript: str = "") -> list[DueReplay]:
    session_id = hook_input.get("session_id", "")
    due = []
    words_from = ["--transcript", transcript] if transcript else []
    for changed in take_changed_surfaces(session_id):
        keep_uncommitted_writes(session_id, changed)
        due.append(DueReplay(changed.repository, changed.names))
    remember_background_commits(session_id, hook_input)
    for repository, commits in take_finished_commits(session_id).items():
        due.append(DueReplay(repository, ["--commits", ",".join(commits), *words_from]))
    return due
