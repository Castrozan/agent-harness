from __future__ import annotations

import os
import sys

_MODULE_DIRECTORY = os.path.dirname(os.path.realpath(__file__))
_ANCESTOR_DIRECTORY = _MODULE_DIRECTORY
_SHARED_MODULE_CANDIDATE_DIRECTORIES = [_MODULE_DIRECTORY]
while _ANCESTOR_DIRECTORY != os.path.dirname(_ANCESTOR_DIRECTORY):
    _ANCESTOR_DIRECTORY = os.path.dirname(_ANCESTOR_DIRECTORY)
    _SHARED_MODULE_CANDIDATE_DIRECTORIES.append(
        os.path.join(_ANCESTOR_DIRECTORY, "common")
    )
for _shared_module_candidate_directory in _SHARED_MODULE_CANDIDATE_DIRECTORIES:
    if (
        os.path.isdir(_shared_module_candidate_directory)
        and _shared_module_candidate_directory not in sys.path
    ):
        sys.path.insert(0, _shared_module_candidate_directory)

from dotfiles_write_ledger import (  # noqa: E402
    append_dotfiles_write,
    dotfiles_writes_recorded_by_other_sessions,
)
from nix_file_location import enclosing_dotfiles_repository  # noqa: E402
from record_dotfiles_write_handler import (  # noqa: E402
    notice_for_uncommitted_writes_of,
)
from shell_command_start_marker import shell_command_start_nanoseconds  # noqa: E402


def handle(hook_input: dict):
    session_id = hook_input.get("session_id", "")
    dotfiles_repository = enclosing_dotfiles_repository(hook_input.get("cwd") or "")
    started_nanoseconds = shell_command_start_nanoseconds(session_id)
    if dotfiles_repository is None or started_nanoseconds is None:
        return None

    from shell_made_dotfiles_writes import paths_left_uncommitted_since

    written_by_other_sessions = dotfiles_writes_recorded_by_other_sessions(session_id)
    for uncommitted_path in paths_left_uncommitted_since(
        dotfiles_repository, started_nanoseconds
    ):
        if uncommitted_path not in written_by_other_sessions:
            append_dotfiles_write(session_id, uncommitted_path)
    return notice_for_uncommitted_writes_of(session_id)
