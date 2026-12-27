from __future__ import annotations

import json
from pathlib import Path

from hook_dispatch import HandlerResult

HOST_IDENTITY_PATH = Path.home() / ".claude" / "host-identity.json"


def host_alias() -> str | None:
    try:
        return json.loads(HOST_IDENTITY_PATH.read_text()).get("alias")
    except (OSError, ValueError, AttributeError):
        return None


def handle(hook_input: dict) -> HandlerResult | None:
    alias = host_alias()
    return HandlerResult(additional_context=f"Host: {alias}") if alias else None
