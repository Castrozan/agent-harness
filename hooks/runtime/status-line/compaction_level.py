from __future__ import annotations

import json
import os
import re
import subprocess

from hook_state_directory import hook_state_directory

WELLKEPT = os.path.expanduser("~/.dotfiles/tools/wellkept")
WELLKEPT_COMMAND = os.path.join(WELLKEPT, "bin/wellkept.mjs")
LEVEL_SOURCES = ("bin/wellkept.mjs", "src/session-level.mjs", "src/scan-transcript.mjs")
COMPACTION_MARK = b'"subtype":"compact_boundary"'
PENDING_RESTORE_SUFFIX = ".failed"
WELLKEPT_TIMEOUT_SECONDS = 10


def compaction_level_text(hook_input: dict) -> str | None:
    session_id = hook_input.get("session_id")
    transcript_path = hook_input.get("transcript_path")
    if not session_id or not transcript_path:
        return _ask_wellkept(hook_input)
    session_files = _session_files(session_id)
    evidence = [
        transcript_path,
        session_files,
        [_modified_at(os.path.join(WELLKEPT, source)) for source in LEVEL_SOURCES],
    ]
    known_path = _known_level_path(session_id)
    known = _read_known_level(known_path)
    offset, has_compaction = _scan(transcript_path, known.get("offset", 0))
    restore_pending = any(
        name.endswith(PENDING_RESTORE_SUFFIX) for name in session_files
    )
    if known.get("evidence") == evidence and not has_compaction and not restore_pending:
        text = known["text"]
    else:
        text = _ask_wellkept(hook_input)
    if text is not None:
        _write_known_level(
            known_path, {"evidence": evidence, "offset": offset, "text": text}
        )
    return text


def _ask_wellkept(hook_input: dict) -> str | None:
    try:
        return subprocess.run(
            ["node", WELLKEPT_COMMAND, "status", "--harness", "claude"],
            input=json.dumps(hook_input),
            capture_output=True,
            text=True,
            check=True,
            timeout=WELLKEPT_TIMEOUT_SECONDS,
        ).stdout
    except (OSError, subprocess.SubprocessError):
        return None


def _scan(transcript_path: str, offset: int) -> tuple[int, bool]:
    try:
        with open(transcript_path, "rb") as transcript:
            if os.fstat(transcript.fileno()).st_size < offset:
                return 0, True
            transcript.seek(offset)
            added = transcript.read()
    except FileNotFoundError:
        return 0, True
    complete = added[: added.rfind(b"\n") + 1]
    return offset + len(complete), COMPACTION_MARK in complete


def _session_files(session_id: str) -> list[str]:
    state_home = os.environ.get("XDG_STATE_HOME") or os.path.expanduser(
        "~/.local/state"
    )
    prefix = re.sub(r"[^A-Za-z0-9_-]", "_", session_id) + "."
    try:
        names = os.listdir(os.path.join(state_home, "wellkept"))
    except FileNotFoundError:
        return []
    return sorted(
        name
        for name in names
        if name.startswith(prefix)
        and name.endswith((PENDING_RESTORE_SUFFIX, ".handoff"))
    )


def _modified_at(path: str) -> int | None:
    try:
        return os.stat(path).st_mtime_ns
    except OSError:
        return None


def _known_level_path(session_id: str) -> str:
    directory = os.path.join(hook_state_directory(), "compaction-levels")
    os.makedirs(directory, mode=0o700, exist_ok=True)
    name = re.sub(r"[^A-Za-z0-9_-]", "_", session_id)
    return os.path.join(directory, f"{name}.json")


def _read_known_level(path: str) -> dict:
    try:
        with open(path) as known_level:
            return json.load(known_level)
    except (OSError, ValueError):
        return {}


def _write_known_level(path: str, known_level: dict) -> None:
    replacement_path = f"{path}.{os.getpid()}"
    with open(replacement_path, "w") as replacement:
        json.dump(known_level, replacement)
    os.replace(replacement_path, path)
