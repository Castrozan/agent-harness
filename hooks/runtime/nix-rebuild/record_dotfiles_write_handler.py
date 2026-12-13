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

from changed_file_paths import collect_changed_file_paths  # noqa: E402
from dotfiles_write_ledger import (  # noqa: E402
    append_dotfiles_write,
    recorded_dotfiles_writes,
)
from nix_file_location import is_inside_dotfiles_repository  # noqa: E402


def handle(hook_input: dict):
    session_id = hook_input.get("session_id", "")
    for changed_path in collect_changed_file_paths(hook_input):
        if is_inside_dotfiles_repository(changed_path):
            append_dotfiles_write(session_id, os.path.abspath(changed_path))
    return notice_for_uncommitted_writes_of(session_id)


def notice_for_uncommitted_writes_of(session_id: str):
    recorded_writes = recorded_dotfiles_writes(session_id)
    if not recorded_writes:
        return None

    from uncommitted_write_status import uncommitted_entries_among

    uncommitted_entries = uncommitted_entries_among(recorded_writes)
    if not uncommitted_entries:
        return None

    from uncommitted_write_notice import notice_to_commit_now

    return notice_to_commit_now(uncommitted_entries)
