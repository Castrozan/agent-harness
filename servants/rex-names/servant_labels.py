from __future__ import annotations

import dataclasses
import re

from catalog import SERVANT_CATALOG
from terminal_multiplexers.rex.worn_names import (
    SERVANT_SEPARATOR,
    name_without_servant,
)

LABEL_CHARACTER_LIMIT = 128
DEFAULT_LABEL_PATTERN = re.compile(r"shell|(?:Window|Block) [0-9a-f]{8}")
LEADING_SPINNER_PATTERN = re.compile(r"^[\u2800-\u28ff✢✳✶✻✽·*]+\s+")
ANY_SERVANT_SUFFIX_PATTERN = re.compile(
    "(?:"
    + re.escape(SERVANT_SEPARATOR)
    + "(?:"
    + "|".join(re.escape(servant["name"]) for servant in SERVANT_CATALOG)
    + "))+$"
)


@dataclasses.dataclass(frozen=True)
class NamedTarget:
    target_id: str
    session_id: str
    is_window: bool
    label: str
    servant: str | None
    title_block_id: str


def is_default_label(label: str) -> bool:
    return DEFAULT_LABEL_PATTERN.fullmatch(label) is not None


def without_spinner(title: str) -> str:
    return LEADING_SPINNER_PATTERN.sub("", title).strip()


def original_label(target: NamedTarget, worn_names: dict[str, dict]) -> str:
    if target.target_id in worn_names:
        return name_without_servant(target.target_id, target.label, worn_names) or ""
    return ANY_SERVANT_SUFFIX_PATTERN.sub("", target.label)


def label_with_servant(name: str, servant: str) -> str:
    suffix = SERVANT_SEPARATOR + servant
    shortened_name = name[: LABEL_CHARACTER_LIMIT - len(suffix)].rstrip()
    return shortened_name + suffix if shortened_name else servant
