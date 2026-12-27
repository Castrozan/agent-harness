#!/usr/bin/env python3

from __future__ import annotations

import contextlib
import fcntl
import json
import os
import time
from pathlib import Path

CLAIM_REFRESH_SECONDS = 15 * 60
CLAIM_RETENTION_SECONDS = 60 * 60

FREE_OWN_NAME = 0
LAPSED_OWN_NAME = 1
FREE_BORROWED_NAME = 2
LAPSED_BORROWED_NAME = 3
HELD_NAME = 4
SHOWN_NAME = 5


def claims_path() -> Path:
    state_home = os.environ.get("XDG_STATE_HOME") or Path.home() / ".local" / "state"
    return Path(state_home) / "servants" / "claims.json"


def recorded_claims(path: Path) -> dict[str, dict]:
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return {}


def name_to_take(
    claims: dict[str, dict], preferred_names: list[str], own_names: set[str], now: float
) -> str:
    claim_holding = {claim["name"]: claim for claim in claims.values()}

    def reluctance(preference_and_name: tuple[int, str]) -> tuple[int, float]:
        preference, servant_name = preference_and_name
        owned = servant_name in own_names
        claim = claim_holding.get(servant_name)
        if claim is None:
            return FREE_OWN_NAME if owned else FREE_BORROWED_NAME, preference
        if now - claim["seen"] > CLAIM_RETENTION_SECONDS:
            return LAPSED_OWN_NAME if owned else LAPSED_BORROWED_NAME, claim["seen"]
        return SHOWN_NAME if claim.get("shown") else HELD_NAME, claim["seen"]

    return min(enumerate(preferred_names), key=reluctance)[1]


def settled_claims(
    claims: dict[str, dict],
    session_id: str,
    preferred_names: list[str],
    own_names: set[str],
    now: float,
    shown: bool = False,
) -> dict[str, dict]:
    known_claims = {
        session: claim
        for session, claim in claims.items()
        if claim["name"] in preferred_names
    }
    held_claim = known_claims.get(session_id)
    servant_name = (
        held_claim["name"]
        if held_claim
        else name_to_take(known_claims, preferred_names, own_names, now)
    )
    kept_claims = {
        session: claim
        for session, claim in known_claims.items()
        if claim["name"] != servant_name
    }
    stays_shown = shown or bool(held_claim and held_claim.get("shown"))
    claim = {"name": servant_name, "seen": now, "shown": stays_shown}
    return {**kept_claims, session_id: claim}


@contextlib.contextmanager
def exclusive_claims_lock(path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path.with_suffix(".lock"), "w") as lock_file:
        fcntl.flock(lock_file, fcntl.LOCK_EX)
        yield


def replace_claims(path: Path, claims: dict[str, dict]) -> None:
    staged_path = path.with_suffix(".staged")
    staged_path.write_text(json.dumps(claims, ensure_ascii=False, indent=1))
    os.replace(staged_path, path)


def _recently_recorded_name(
    path: Path, session_id: str, preferred_names: list[str], now: float, shown: bool
) -> str | None:
    claim = recorded_claims(path).get(session_id)
    if claim is None or claim["name"] not in preferred_names:
        return None
    if now - claim["seen"] >= CLAIM_REFRESH_SECONDS:
        return None
    if shown and not claim.get("shown"):
        return None
    return claim["name"]


def claimed_name(
    session_id: str,
    preferred_names: list[str],
    own_names: set[str],
    shown: bool = False,
) -> str:
    path = claims_path()
    now = time.time()
    recorded_name = _recently_recorded_name(
        path, session_id, preferred_names, now, shown
    )
    if recorded_name:
        return recorded_name
    try:
        with exclusive_claims_lock(path):
            claims = settled_claims(
                recorded_claims(path),
                session_id,
                preferred_names,
                own_names,
                now,
                shown,
            )
            replace_claims(path, claims)
    except OSError:
        claims = settled_claims(
            recorded_claims(path),
                session_id,
                preferred_names,
                own_names,
                now,
                shown,
        )
    return claims[session_id]["name"]
