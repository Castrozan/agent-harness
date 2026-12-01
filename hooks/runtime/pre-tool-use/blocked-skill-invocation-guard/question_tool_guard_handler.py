from __future__ import annotations

import sys
from pathlib import Path

_MODULE_DIRECTORY = Path(__file__).resolve().parent
for _shared_module_candidate_directory in [_MODULE_DIRECTORY] + [
    ancestor / "common" for ancestor in _MODULE_DIRECTORY.parents
]:
    _shared_module_candidate_path = str(_shared_module_candidate_directory)
    if (
        _shared_module_candidate_directory.is_dir()
        and _shared_module_candidate_path not in sys.path
    ):
        sys.path.insert(0, _shared_module_candidate_path)

from hook_dispatch import HandlerResult  # noqa: E402

QUESTION_TOOL_NAMES = frozenset(
    {"AskUserQuestion", "question", "request_user_input", "clarify"}
)
QUESTION_TOOL_MATCHER = "|".join(sorted(QUESTION_TOOL_NAMES))

QUESTION_TOOL_BLOCK_MESSAGE = (
    "Question tools are blocked for every agent. Do not retry this call. "
    "If the user's prior decisions, repeated preferences, or stated stances already "
    "settle this choice, apply that decision model and proceed without asking. "
    "Otherwise end your turn with a reply that explains the answer you need: restate "
    "the choice, its options, and the facts separating them."
)


def handle(hook_input):
    if hook_input.get("tool_name", "") not in QUESTION_TOOL_NAMES:
        return None
    return HandlerResult(
        decision="deny",
        reason=QUESTION_TOOL_BLOCK_MESSAGE,
        system_message=QUESTION_TOOL_BLOCK_MESSAGE,
    )
