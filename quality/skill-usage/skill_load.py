from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

DOTFILES_PLUGIN_PREFIX = "dotfiles:"
CHANNELS = ("agent", "typed", "pinned", "opened")
AGENT_CHOSEN_CHANNELS = ("agent", "opened")


@dataclass(frozen=True)
class SkillLoad:
    skill: str
    channel: str
    session_identifier: str
    timestamp: datetime
    prompt: str | None


def catalogue_skill_name(invoked_name: str) -> str | None:
    name = invoked_name.strip().removeprefix("/")
    if ":" not in name:
        return name or None
    if name.startswith(DOTFILES_PLUGIN_PREFIX):
        return name.removeprefix(DOTFILES_PLUGIN_PREFIX) or None
    return None


def parsed_timestamp(raw_timestamp: object) -> datetime | None:
    if not isinstance(raw_timestamp, str):
        return None
    try:
        return datetime.fromisoformat(raw_timestamp.replace("Z", "+00:00"))
    except ValueError:
        return None
