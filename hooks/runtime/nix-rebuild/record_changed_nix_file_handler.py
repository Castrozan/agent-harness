from __future__ import annotations

import os

from changed_file_paths import collect_changed_file_paths
from nix_file_location import (
    has_nix_file_extension,
    is_inside_dotfiles_repository,
)
from nix_rebuild_ledger import append_changed_nix_file


def handle(hook_input: dict):
    session_id = hook_input.get("session_id", "")
    for changed_path in collect_changed_file_paths(hook_input):
        if has_nix_file_extension(changed_path) and is_inside_dotfiles_repository(
            changed_path
        ):
            append_changed_nix_file(session_id, os.path.abspath(changed_path))
    return None
