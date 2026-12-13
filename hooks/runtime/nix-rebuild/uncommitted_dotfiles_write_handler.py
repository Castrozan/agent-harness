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
    read_and_clear_dotfiles_writes,
)
from hook_dispatch import HandlerResult  # noqa: E402

SUBAGENT_STOP_EVENT_NAME = "SubagentStop"


def handle(hook_input: dict):
    if hook_input.get("hook_event_name") == SUBAGENT_STOP_EVENT_NAME:
        return None

    session_id = hook_input.get("session_id", "")
    written_paths = read_and_clear_dotfiles_writes(session_id)
    if not written_paths:
        return None

    from uncommitted_write_status import uncommitted_entries_among

    uncommitted_entries = uncommitted_entries_among(written_paths)
    if not uncommitted_entries:
        return None

    for written_path in written_paths:
        append_dotfiles_write(session_id, written_path)
    return HandlerResult(
        decision="block",
        reason=(
            "This session wrote into the dotfiles checkout and left it dirty: "
            f"{', '.join(uncommitted_entries)}. Stage each path by name and commit "
            "it in the repository that owns it; after a submodule commit, commit "
            "the superproject's pointer to it as well. Revert a write that should "
            "not land. The turn cannot end while these stay uncommitted."
        ),
    )
