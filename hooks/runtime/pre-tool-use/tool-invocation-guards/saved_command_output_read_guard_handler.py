from __future__ import annotations

import itertools
import os
import re

from hook_dispatch import HandlerResult

OUTPUT_LIMIT_VARIABLE = "BASH_MAX_OUTPUT_LENGTH"
DEFAULT_READ_LINE_COUNT = 2000
SAVED_COMMAND_OUTPUT_PATH = re.compile(
    r"/\.claude/projects/.+/tool-results/[^/]+\.txt$"
    r"|/claude-\d+/.+/tasks/[^/]+\.output$"
)


def requested_slice_exceeds(path, offset, line_count, character_limit):
    first_line_index = max(offset - 1, 0)
    characters_read = 0
    with open(path, encoding="utf-8", errors="replace") as saved_output:
        for line in itertools.islice(
            saved_output, first_line_index, first_line_index + line_count
        ):
            characters_read += len(line)
            if characters_read > character_limit:
                return True
    return False


def denial_message(character_limit):
    return (
        f"This read would load more than {character_limit} characters of saved command "
        "output, the amount the command's own output was already limited to. Search the "
        "file with `rg -n PATTERN FILE`, or Read a smaller range with `offset` and "
        "`limit`. For very long lines, extract the needed fields with `jq` or `cut -c`."
    )


def handle(hook_input):
    tool_input = hook_input.get("tool_input") or {}
    path = tool_input.get("file_path") or ""
    declared_limit = os.environ.get(OUTPUT_LIMIT_VARIABLE, "")
    if not declared_limit.isdigit() or not SAVED_COMMAND_OUTPUT_PATH.search(path):
        return None
    character_limit = int(declared_limit)
    try:
        exceeds_limit = requested_slice_exceeds(
            path,
            int(tool_input.get("offset") or 1),
            int(tool_input.get("limit") or DEFAULT_READ_LINE_COUNT),
            character_limit,
        )
    except (OSError, ValueError):
        return None
    if not exceeds_limit:
        return None
    message = denial_message(character_limit)
    return HandlerResult(decision="deny", reason=message, system_message=message)
