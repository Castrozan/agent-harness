from __future__ import annotations

import os
import subprocess

from finished_commits import enclosing_working_tree, paths_named_in
from hook_dispatch import HandlerResult
from replay_settings import setting_number
from session_scoped_path_ledger import (
    append_path_to_session_ledger,
    read_session_ledger,
)

SHOWN_LEDGER_NAME = "recorded-behavior"
RECORD_FOLDER = "behavior"
LIST_TIMEOUT_SECONDS = 4
PATH_FIELDS = ("file_path", "notebook_path", "path")


def _named_paths(hook_input: dict) -> list[str]:
    tool_input = hook_input.get("tool_input")
    if not isinstance(tool_input, dict):
        return []
    directory = hook_input.get("cwd") or os.getcwd()
    fields = [tool_input[field] for field in PATH_FIELDS if tool_input.get(field)]
    named = [os.path.join(directory, os.path.expanduser(field)) for field in fields]
    command = tool_input.get("command")
    if isinstance(command, str):
        named += paths_named_in(command, directory)
    return named


def _has_record(working_tree: str) -> bool:
    if os.path.isdir(os.path.join(working_tree, RECORD_FOLDER)):
        return True
    shared = subprocess.run(
        ["git", "cat-file", "-e", f"origin/HEAD:{RECORD_FOLDER}"],
        cwd=working_tree,
        capture_output=True,
    )
    return shared.returncode == 0


def _paths_by_recorded_tree(paths: list[str]) -> dict[str, list[str]]:
    paths_by_tree: dict[str, list[str]] = {}
    for path in dict.fromkeys(os.path.realpath(path) for path in paths):
        working_tree = enclosing_working_tree(path)
        if working_tree and path != working_tree:
            paths_by_tree.setdefault(working_tree, []).append(path)
    return {tree: named for tree, named in paths_by_tree.items() if _has_record(tree)}


def _notice(working_tree: str, entries: list[str], most_shown: int) -> str:
    shown = "\n".join(f"- {entry}" for entry in entries[:most_shown])
    left_out = len(entries) - most_shown
    more = (
        f"\n{left_out} more: `replay behavior list PATH` in {working_tree}"
        if left_out > 0
        else ""
    )
    return (
        "Behavior Lucas asked for in the code this names, recorded in "
        f"{working_tree}/{RECORD_FOLDER}. Keep it unless his newer words change it; "
        "then edit the entry in the same work. One marked 'on this branch only' is "
        f"unconfirmed: weigh it like a commit message.\n{shown}{more}"
    )


def handle(hook_input: dict):
    paths_by_tree = _paths_by_recorded_tree(_named_paths(hook_input))
    if not paths_by_tree:
        return None
    reader = f"{hook_input.get('session_id', '')}{hook_input.get('agent_id') or ''}"
    listings = {
        tree: subprocess.Popen(
            ["replay", "behavior", "list", *paths],
            cwd=tree,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
        )
        for tree, paths in paths_by_tree.items()
    }

    def finish() -> HandlerResult | None:
        already_shown = set(read_session_ledger(SHOWN_LEDGER_NAME, reader))
        notices = []
        for tree, listing in listings.items():
            try:
                lines = listing.communicate(timeout=LIST_TIMEOUT_SECONDS)[0].splitlines()
            except subprocess.TimeoutExpired:
                listing.kill()
                continue
            entries = [line for line in lines if f"{tree} {line}" not in already_shown]
            if not entries:
                continue
            most_shown = setting_number("behaviors-shown")
            for entry in entries[:most_shown]:
                append_path_to_session_ledger(
                    SHOWN_LEDGER_NAME, reader, f"{tree} {entry}"
                )
            notices.append(_notice(tree, entries, most_shown))
        return HandlerResult(additional_context="\n\n".join(notices)) if notices else None

    return finish
