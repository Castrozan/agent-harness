from __future__ import annotations

from dotfiles_write_ledger import forget_dotfiles_writes, recorded_dotfiles_writes


def uncommitted_work_of(session_id: str) -> list[str]:
    recorded_writes = recorded_dotfiles_writes(session_id)
    if not recorded_writes:
        return []
    from known_dirty_paths import author_by_dirty_path
    from uncommitted_write_status import uncommitted_entries_among

    author_by_path = author_by_dirty_path()
    owed_entries = [
        entry
        for entry in uncommitted_entries_among(recorded_writes)
        if author_by_path.get(entry, session_id) == session_id
    ]
    if not owed_entries:
        forget_dotfiles_writes(session_id)
    return owed_entries
