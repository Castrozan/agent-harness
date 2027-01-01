from __future__ import annotations

import os
import re
import shlex
import sys
from pathlib import Path

from hook_dispatch import HandlerResult
from shell_command_invocation_position import (
    COMMAND_INVOCATION_POSITION_PREFIX,
)
from shell_read_only_inspection_command import (
    command_text_the_shell_executes,
)

OUTSIDE_REPOSITORY_OVERRIDE_SENTINEL = "WORKTREE_OUTSIDE_REPOSITORY_SANCTIONED=1"
CANONICAL_WORKTREE_DIRECTORY = ".worktrees"
BUILT_IN_WORKTREE_DIRECTORY = ".claude/worktrees"
ACCEPTED_WORKTREE_DIRECTORIES = (
    CANONICAL_WORKTREE_DIRECTORY,
    BUILT_IN_WORKTREE_DIRECTORY,
)
WORKTREE_CREATION_PATTERN = (
    rf"{COMMAND_INVOCATION_POSITION_PREFIX}git\b[^;&|\n]*?"
    r"\b(?:worktree\s+add|sap\s+(?:add|new))\b"
)
FLAGS_TAKING_A_SEPARATE_VALUE = ("-b", "-B", "--reason", "--track", "--include")
CREATION_VERBS = ("add", "new")
PLAIN_GIT_CREATION_PATTERN = (
    rf"{COMMAND_INVOCATION_POSITION_PREFIX}git\b[^;&|\n]*?\bworktree\s+add\b"
)
RUST_LOCK_FILE_NAME = "Cargo.lock"
WORKTREE_LOCATION_REFERENCE_FILE_PATH = "~/.claude/hooks/worktree-location.md"


def worktree_creation_segments(command: str):
    for segment in re.split(r"[;&|\n]+", command):
        if re.search(WORKTREE_CREATION_PATTERN, f"\n{segment}"):
            yield segment


def destination_argument_of(segment: str):
    try:
        argument_vector = shlex.split(segment, comments=True)
    except ValueError:
        return None
    verb_positions = [
        position
        for position, argument in enumerate(argument_vector)
        if argument in CREATION_VERBS
    ]
    if not verb_positions:
        return None
    remaining = argument_vector[verb_positions[0] + 1 :]
    while remaining:
        candidate = remaining[0]
        if candidate in FLAGS_TAKING_A_SEPARATE_VALUE:
            remaining = remaining[2:]
            continue
        if candidate.startswith("-"):
            remaining = remaining[1:]
            continue
        return candidate
    return None


def destination_is_inside_a_repository_worktree_directory(destination: str) -> bool:
    components = [
        component
        for component in destination.replace("\\", "/").split("/")
        if component not in ("", ".")
    ]
    if ".." in components:
        return False
    for accepted in ACCEPTED_WORKTREE_DIRECTORIES:
        accepted_components = accepted.split("/")
        span = len(accepted_components)
        if any(
            components[start : start + span] == accepted_components
            for start in range(len(components) - span)
        ):
            return True
    return False


def build_denial_reason(destination: str) -> str:
    return (
        f"BLOCKED (Bash): creating a worktree at '{destination}' puts it outside "
        f"the repository. Worktrees live under {CANONICAL_WORKTREE_DIRECTORY}/ "
        f"inside the repo; read {WORKTREE_LOCATION_REFERENCE_FILE_PATH} for the "
        f"accepted paths and the override."
    )


def directory_named_after(segment: str, word: str) -> str | None:
    try:
        arguments = shlex.split(segment.strip(" \t(){}"), comments=True)
    except ValueError:
        return None
    if word == "cd" and arguments[:1] != ["cd"]:
        return None
    if word not in arguments[:-1]:
        return None
    return os.path.expanduser(arguments[arguments.index(word) + 1])


def is_inside_a_rust_repository(directory: Path) -> bool:
    for candidate in (directory, *directory.parents):
        if (candidate / RUST_LOCK_FILE_NAME).is_file():
            return True
        if (candidate / ".git").exists():
            return False
    return False


def cold_rust_worktree_violation(executed_command: str, working_directory: str):
    if sys.platform != "darwin":
        return None
    directory = Path(working_directory)
    for segment in re.split(r"[;&|\n]+", executed_command):
        entered_directory = directory_named_after(segment, "cd")
        if entered_directory is not None:
            directory = directory / entered_directory
            continue
        if not re.search(PLAIN_GIT_CREATION_PATTERN, f"\n{segment}"):
            continue
        if destination_argument_of(segment) is None:
            continue
        repository = directory / (directory_named_after(segment, "-C") or "")
        if is_inside_a_rust_repository(Path(os.path.abspath(repository))):
            reason = (
                "BLOCKED (Bash): `git worktree add` starts this Rust repository "
                "with a cold build. From its root run `mkdir -p .worktrees && git "
                "sap new -b <branch> .worktrees/<branch> origin/main`, which starts "
                "warm. For an existing branch: `git sap new .worktrees/<branch> "
                "<branch>`. Add `--cold` only when a cold build is the point."
            )
            return HandlerResult(decision="deny", reason=reason, system_message=reason)
    return None


def _worktree_violation(command, working_directory):
    executed_command = command_text_the_shell_executes(command)
    for segment in worktree_creation_segments(executed_command):
        destination = destination_argument_of(segment)
        if destination is None:
            continue
        if destination_is_inside_a_repository_worktree_directory(destination):
            continue
        reason = build_denial_reason(destination)
        return HandlerResult(decision="deny", reason=reason, system_message=reason)
    return cold_rust_worktree_violation(executed_command, working_directory)


def handle(hook_input):
    if hook_input.get("tool_name", "") != "Bash":
        return None
    command = (hook_input.get("tool_input", {}) or {}).get("command", "") or ""
    if OUTSIDE_REPOSITORY_OVERRIDE_SENTINEL in command:
        return None
    return _worktree_violation(command, hook_input.get("cwd") or os.getcwd())
