from __future__ import annotations

import base64
import hashlib
import json
import os
import re
import stat
import subprocess
import time
import uuid

from herdr_agent_session_report_handler import (
    non_empty_string_or_none,
    reportable_agent_session_identifier,
)
from herdr_pane_client import belongs_to_a_subagent


def handle(hook_input: dict) -> None:
    block = os.environ.get("REX_BLOCK")
    token = os.environ.get("OSC7577_TOKEN")
    if (
        os.environ.get("CODEX_REX_AUTORESTORE") != "1"
        or not block
        or not token
        or belongs_to_a_subagent(hook_input)
    ):
        return
    identifier = reportable_agent_session_identifier(
        hook_input, "codex", non_empty_string_or_none(hook_input.get("transcript_path"))
    )
    if identifier is None:
        return
    try:
        if str(uuid.UUID(identifier)) != identifier:
            return
        report_resume(block, token, identifier)
    except (OSError, ValueError, subprocess.SubprocessError):
        return


def report_resume(block: str, token: str, identifier: str) -> None:
    state = subprocess.check_output(
        [
            "rex",
            "--autostart=false",
            "--timeout=1s",
            "block",
            "call",
            "-b",
            block,
            "process",
        ],
        stderr=subprocess.DEVNULL,
        timeout=1.5,
    )
    foreground = json.loads(state).get("foreground") or {}
    pid = foreground.get("pid")
    if foreground.get("name") != "codex" or not isinstance(pid, int) or pid < 1:
        return
    terminal = subprocess.check_output(
        ["ps", "-p", str(pid), "-o", "tty="],
        stderr=subprocess.DEVNULL,
        text=True,
        timeout=0.5,
    ).strip()
    if not re.fullmatch(r"ttys[0-9a-z]+|pts/[0-9]+", terminal):
        return
    arguments = ",".join(
        base64.b64encode(argument.encode()).decode()
        for argument in ("codex", "resume", identifier)
    )
    body = f"pid={pid}:time={int(time.time())}:argv={arguments}"
    digest = hashlib.sha256(f"{body}:{token}".encode()).hexdigest()
    descriptor = os.open(
        f"/dev/{terminal}", os.O_WRONLY | os.O_NOCTTY | os.O_NONBLOCK | os.O_NOFOLLOW
    )
    try:
        device = os.fstat(descriptor)
        if stat.S_ISCHR(device.st_mode) and device.st_uid == os.geteuid():
            os.write(descriptor, f"\x1b]7577;{body}:mac={digest}\x1b\\".encode())
    finally:
        os.close(descriptor)
