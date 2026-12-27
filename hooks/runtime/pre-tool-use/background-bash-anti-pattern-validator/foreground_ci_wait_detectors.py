from __future__ import annotations

import re

from shell_read_only_inspection_command import (
    offset_lies_in_text_the_shell_never_runs,
)

COMMANDS_THAT_BLOCK_UNTIL_CI_FINISHES = (
    r"(?<![-\w])gh\b[^|;&\n]*?(?<![-\w])run\s+watch\b",
    r"(?<![-\w])gh\b[^|;&\n]*?(?<![-\w])pr\s+checks\b[^|;&\n]*?--watch\b",
)

HELP_FLAGS_THAT_RETURN_IMMEDIATELY = r"--help\b|(?<!\w)-h\b"


def segment_containing_offset(command_string, offset):
    return re.split(r"[|;&\n]", command_string[offset:], maxsplit=1)[0]


def command_waits_on_ci_in_the_foreground(command_string):
    return any(
        _ci_wait_invocation_runs_in_the_foreground(command_string, match.start())
        for pattern in COMMANDS_THAT_BLOCK_UNTIL_CI_FINISHES
        for match in re.finditer(pattern, command_string)
    )


def _ci_wait_invocation_runs_in_the_foreground(command_string, offset):
    invocation_segment = segment_containing_offset(command_string, offset)
    if re.search(HELP_FLAGS_THAT_RETURN_IMMEDIATELY, invocation_segment):
        return False
    return not offset_lies_in_text_the_shell_never_runs(command_string, offset)
