#!/usr/bin/env python3

from __future__ import annotations

import time

from claims import claimed_name, claims_path, recently_recorded_name
from fleet import names_owned_by_this_machine
from roster import SERVANT_ROSTER  # noqa: E402


def _servants_from_roster(roster_text: str) -> list[dict]:
    servants = []
    for roster_line in roster_text.strip().splitlines():
        if not roster_line.strip():
            continue
        name, _, personality = roster_line.partition("|")
        servants.append({"name": name.strip(), "personality": personality.strip()})
    return servants


SERVANT_CATALOG = _servants_from_roster(SERVANT_ROSTER)

assert len({entry["name"] for entry in SERVANT_CATALOG}) == len(SERVANT_CATALOG), (
    "every servant needs a unique name, because the name is the whole identity "
    "other agents address the session by"
)
assert all(entry["personality"] for entry in SERVANT_CATALOG), (
    "every servant needs a personality after the |, because it is the only part "
    "the session itself ever sees"
)

SERVANTS_BY_NAME = {entry["name"]: entry for entry in SERVANT_CATALOG}


def _pairing_score(session_id: str, servant_name: str) -> bytes:
    pair = f"{session_id or 'unknown'}\x00{servant_name}".encode("utf-8")
    import hashlib

    return hashlib.sha256(pair).digest()


def _names_by_preference_of(session_id: str) -> list[str]:
    return sorted(
        SERVANTS_BY_NAME,
        key=lambda servant_name: _pairing_score(session_id, servant_name),
        reverse=True,
    )


def select_servant_for_session(session_id: str, shown: bool = False) -> dict:
    recorded_name = recently_recorded_name(
        claims_path(), session_id, list(SERVANTS_BY_NAME), time.time(), shown
    )
    if recorded_name:
        return SERVANTS_BY_NAME[recorded_name]
    preferred_names = _names_by_preference_of(session_id)
    own_names = names_owned_by_this_machine(preferred_names)
    return SERVANTS_BY_NAME[claimed_name(session_id, preferred_names, own_names, shown)]
