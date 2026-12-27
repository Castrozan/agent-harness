from __future__ import annotations

import os

from shell_simple_commands import simple_commands_in

DISOWNING_WORDS = [":", "not-mine"]


def disown_paths_named_in(command_text: str, uncommitted_entries: list[str]) -> bool:
    named_paths = [
        word
        for words in simple_commands_in(command_text)
        if words[:2] == DISOWNING_WORDS
        for word in words[2:]
    ]
    disowned = [
        entry
        for entry in uncommitted_entries
        if any(_names(named_path, entry) for named_path in named_paths)
    ]
    if disowned:
        from known_dirty_paths import disown

        disown(disowned)
    return bool(disowned)


def _names(named_path: str, entry: str) -> bool:
    if os.path.isabs(os.path.expanduser(named_path)):
        return os.path.realpath(os.path.expanduser(named_path)) == entry
    return entry.endswith(os.sep + os.path.normpath(named_path))
