from __future__ import annotations

from changed_file_paths import collect_changed_file_paths
from worked_repository import is_inside_a_repository


def handle(hook_input: dict) -> None:
    paths_about_to_change = [
        path
        for path in collect_changed_file_paths(hook_input)
        if is_inside_a_repository(path)
    ]
    if not paths_about_to_change:
        return

    from clean_before_edit_marker import (
        forget_clean_before_edit,
        remember_clean_before_edit,
    )
    from session_write_ledger import paths_waiting_for_the_stop
    from uncommitted_write_status import uncommitted_entries_among

    session_id = hook_input.get("session_id", "")
    own_paths = set(paths_waiting_for_the_stop(session_id))
    for path in paths_about_to_change:
        forget_clean_before_edit(session_id, path)
        if own_paths.issuperset(uncommitted_entries_among([path])):
            remember_clean_before_edit(session_id, path)
