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


from hook_dispatch import HandlerResult  # noqa: E402

FOREGROUND_WAIT_CEILING_MILLISECONDS = 5000


def handle(hook_input):
    tool_input = hook_input.get("tool_input")
    if not isinstance(tool_input, dict) or tool_input.get("background") is True:
        return None
    requested_timeout = tool_input.get("timeout")
    if (
        isinstance(requested_timeout, int)
        and 0 < requested_timeout <= FOREGROUND_WAIT_CEILING_MILLISECONDS
    ):
        return None
    return HandlerResult(
        decision="allow",
        updated_input=tool_input | {"timeout": FOREGROUND_WAIT_CEILING_MILLISECONDS},
    )
