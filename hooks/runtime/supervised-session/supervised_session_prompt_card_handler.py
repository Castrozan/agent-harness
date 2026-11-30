from __future__ import annotations

from hook_dispatch import HandlerResult
from supervised_session_card import session_card

CARD_CONTEXT_HEADING = (
    "Current supervised session card. A hook shows it to the user after every "
    "reply, so route their words with dotfiles-session and never repeat it."
)


def handle(hook_input: dict):
    card = session_card(hook_input.get("session_id", ""), ("--while-running",))
    if not card:
        return None
    return HandlerResult(additional_context=f"{CARD_CONTEXT_HEADING}\n\n{card}")
