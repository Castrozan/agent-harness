from __future__ import annotations

from hook_dispatch import HandlerResult

QUESTION_TOOL_NAMES = frozenset({"AskUserQuestion", "question", "request_user_input"})
QUESTION_TOOL_MATCHER = "|".join(sorted(QUESTION_TOOL_NAMES))

QUESTION_TOOL_BLOCK_MESSAGE = (
    "Question tools are blocked for every agent. Do not retry this call. "
    "Run `memory-system recall` with your question. When an active "
    "directive or the user's own words in this session settle this choice, act on it "
    "and cite the directive id. Otherwise end your turn with a reply that explains the "
    "answer you need: restate the choice, its options, and the facts separating them. "
    "Once the user answers, record the preference behind it with `orchestrator user "
    "add`, or `orchestrator user supersede` when it contradicts an active directive."
)


def handle(hook_input):
    if hook_input.get("tool_name", "") not in QUESTION_TOOL_NAMES:
        return None
    return HandlerResult(
        decision="deny",
        reason=QUESTION_TOOL_BLOCK_MESSAGE,
        system_message=QUESTION_TOOL_BLOCK_MESSAGE,
    )
