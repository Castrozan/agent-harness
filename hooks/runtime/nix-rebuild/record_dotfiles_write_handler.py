from __future__ import annotations

import os

from changed_file_paths import collect_changed_file_paths
from dotfiles_write_ledger import append_dotfiles_write
from nix_file_location import is_inside_dotfiles_repository


def handle(hook_input: dict) -> None:
    session_id = hook_input.get("session_id", "")
    for changed_path in collect_changed_file_paths(hook_input):
        if is_inside_dotfiles_repository(changed_path):
            append_dotfiles_write(session_id, os.path.abspath(changed_path))
