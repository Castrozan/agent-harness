from __future__ import annotations

from collections import namedtuple

from changed_surfaces import keep_uncommitted_writes, take_changed_surfaces
from finished_commits import (
    abandoned_transcripts,
    remember_background_commits,
    take_finished_commits,
)

DueReplay = namedtuple("DueReplay", "repository arguments")


def take_due_replays(hook_input: dict) -> list[DueReplay]:
    session_id = hook_input.get("session_id", "")
    return take_surface_replays(session_id) + _commit_replays(session_id, hook_input, "")


def take_surface_replays(session_id: str) -> list[DueReplay]:
    due = []
    for changed in take_changed_surfaces(session_id):
        keep_uncommitted_writes(session_id, changed)
        due.append(DueReplay(changed.repository, changed.names))
    return due


def take_settled_replays(
    hook_input: dict, abandoned_seconds: int
) -> list[DueReplay]:
    due = _commit_replays(
        hook_input.get("session_id", ""),
        hook_input,
        hook_input.get("transcript_path", ""),
    )
    for session_id, transcript in abandoned_transcripts(abandoned_seconds).items():
        due += _commit_replays(session_id, {}, transcript)
    return due


def _commit_replays(
    session_id: str, hook_input: dict, transcript: str
) -> list[DueReplay]:
    remember_background_commits(session_id, hook_input)
    words_from = ["--transcript", transcript] if transcript else []
    return [
        DueReplay(repository, ["--commits", ",".join(commits), *words_from])
        for repository, commits in take_finished_commits(session_id).items()
    ]
