from __future__ import annotations

from hook_dispatch import HandlerResult
from replay_report import take_report


def handle(hook_input: dict) -> HandlerResult | None:
    report = take_report(hook_input.get("session_id", ""))
    return HandlerResult(additional_context=report) if report else None
