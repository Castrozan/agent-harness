from __future__ import annotations

import os

from session_write_ledger import (
    forget_session_writes,
    paths_waiting_for_the_stop,
    recorded_session_writes,
)


def uncommitted_work_of(session_id: str) -> list[str]:
    recorded_writes = recorded_session_writes(session_id)
    if not recorded_writes:
        return []
    from known_dirty_paths import author_by_dirty_path, forget_paths
    from uncommitted_write_status import uncommitted_entries_among
    from worked_repository import enclosing_repository, is_busy_with_an_operation

    author_by_path = author_by_dirty_path()
    uncommitted_entries = set(uncommitted_entries_among(recorded_writes))
    owed_entries = [
        entry
        for entry in sorted(uncommitted_entries)
        if author_by_path.get(entry, session_id) == session_id
        and not is_busy_with_an_operation(enclosing_repository(entry) or entry)
    ]
    committed_paths = [
        path
        for path in map(os.path.realpath, recorded_writes)
        if author_by_path.get(path) == session_id and path not in uncommitted_entries
    ]
    if committed_paths:
        forget_paths(committed_paths)
    if not owed_entries:
        forget_session_writes(session_id)
    return owed_entries


def work_owed_now_by(session_id: str) -> list[str]:
    from uncommitted_write_status import is_submodule_pin

    waiting_paths = set(paths_waiting_for_the_stop(session_id))
    if waiting_paths.issuperset(recorded_session_writes(session_id)):
        return []
    return [
        entry
        for entry in uncommitted_work_of(session_id)
        if entry not in waiting_paths and not is_submodule_pin(entry)
    ]
