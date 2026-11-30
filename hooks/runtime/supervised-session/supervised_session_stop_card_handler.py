from __future__ import annotations

from hook_dispatch import HandlerResult
from supervised_session_card import session_card

FINISHED_CARD_ONCE = ("--once-when-finished",)


def handle(hook_input: dict):
    if hook_input.get("hook_event_name") == "SubagentStop":
        return None
    card = session_card(hook_input.get("session_id", ""), FINISHED_CARD_ONCE)
    if not card:
        return None
    return HandlerResult(system_message="\n" + card)
