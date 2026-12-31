#!/usr/bin/env python3

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

SESSION_META_RECORD_TYPE = "session_meta"
REX_CODEX_SESSION_OPTION = "--rex-codex-session"


def _rollout_contains_session(rollout_path, session_identifier):
    try:
        with rollout_path.open(encoding="utf-8") as rollout_file:
            first_record = json.loads(rollout_file.readline())
    except (OSError, json.JSONDecodeError):
        return False
    if not isinstance(first_record, dict):
        return False
    if first_record.get("type") != SESSION_META_RECORD_TYPE:
        return False
    payload = first_record.get("payload")
    return isinstance(payload, dict) and payload.get("id") == session_identifier


def rollout_persists_session(sessions_directory: Path, session_identifier: str) -> bool:
    if not sessions_directory.is_dir():
        return False
    expected_filename_suffix = f"-{session_identifier}.jsonl"
    for rollout_path in sessions_directory.rglob("rollout-*.jsonl"):
        if not rollout_path.name.endswith(expected_filename_suffix):
            continue
        if _rollout_contains_session(rollout_path, session_identifier):
            return True
    return False


def fail(message: str) -> int:
    print(f"Codex session restart refused: {message}", file=sys.stderr)
    return 1


def _validate_inherited_session(session_identifier):
    inherited_session_identifier = os.environ.get("CODEX_THREAD_ID", "").strip()
    if (
        inherited_session_identifier
        and inherited_session_identifier != session_identifier
    ):
        return fail(
            f"Rex targets {session_identifier}, but the running "
            f"Codex session is {inherited_session_identifier}."
        )
    return None


def _validate_saved_rollout(session_identifier):
    codex_home = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")
    if not rollout_persists_session(codex_home / "sessions", session_identifier):
        return fail(
            f"session {session_identifier} has no saved rollout; the running process "
            "was left untouched."
        )
    return 0


def _preflight_session_identifier(session_identifier):
    failure = _validate_inherited_session(session_identifier)
    if failure is not None:
        return failure
    return _validate_saved_rollout(session_identifier)


def main() -> int:
    if len(sys.argv) != 3 or sys.argv[1] != REX_CODEX_SESSION_OPTION:
        return fail(f"expected {REX_CODEX_SESSION_OPTION} SESSION.")
    return _preflight_session_identifier(sys.argv[2])


if __name__ == "__main__":
    raise SystemExit(main())
