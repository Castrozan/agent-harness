from __future__ import annotations

import os

from changed_file_paths import collect_changed_file_paths
from dotfiles_write_ledger import append_dotfiles_write
from nix_file_location import is_inside_dotfiles_repository


def handle(hook_input: dict) -> None:
    session_id = hook_input.get("session_id", "")
    changed_paths = [
        os.path.abspath(path)
        for path in collect_changed_file_paths(hook_input)
        if is_inside_dotfiles_repository(path)
    ]
    if not changed_paths:
        return
    from known_dirty_paths import record_author

    record_author(session_id, changed_paths)
    for changed_path in changed_paths:
        append_dotfiles_write(session_id, changed_path)
