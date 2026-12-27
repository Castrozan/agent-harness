from __future__ import annotations

import json
from pathlib import Path

from hook_dispatch import HandlerResult
from session_context_command_runner import run_cmd

HOST_IDENTITY_PATH = Path.home() / "clawde" / "host-identity.json"


def host_alias() -> str | None:
    try:
        return json.loads(HOST_IDENTITY_PATH.read_text()).get("alias")
    except (OSError, ValueError, AttributeError):
        return None


def git_state() -> str | None:
    exit_code, porcelain = run_cmd(["git", "status", "--porcelain=v2", "--branch"])
    if exit_code != 0:
        return None
    lines = porcelain.splitlines()
    headers = dict(
        line.removeprefix("# branch.").split(" ", 1)
        for line in lines
        if line.startswith("# branch.")
    )
    changed_paths = sum(not line.startswith("#") for line in lines)
    ahead, behind = (int(count) for count in headers.get("ab", "+0 -0").split())
    states = [f"Git: {headers.get('head', 'detached')}"]
    if changed_paths:
        states.append(f"{changed_paths} uncommitted")
    if ahead:
        states.append(f"{ahead} ahead")
    if behind:
        states.append(f"{-behind} behind")
    return ", ".join(states)


def handle(hook_input: dict):
    alias = host_alias()
    parts = [f"Host: {alias}" if alias else None, git_state()]
    banner = ". ".join(part for part in parts if part)
    return HandlerResult(additional_context=banner) if banner else None
