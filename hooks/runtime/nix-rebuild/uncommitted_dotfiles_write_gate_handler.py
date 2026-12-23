from __future__ import annotations

import os
import sys

_MODULE_DIRECTORY = os.path.dirname(os.path.realpath(__file__))
_ANCESTOR_DIRECTORY = _MODULE_DIRECTORY
_SHARED_MODULE_CANDIDATE_DIRECTORIES = [_MODULE_DIRECTORY]
while _ANCESTOR_DIRECTORY != os.path.dirname(_ANCESTOR_DIRECTORY):
    _ANCESTOR_DIRECTORY = os.path.dirname(_ANCESTOR_DIRECTORY)
    _SHARED_MODULE_CANDIDATE_DIRECTORIES.append(
        os.path.join(_ANCESTOR_DIRECTORY, "common")
    )
for _shared_module_candidate_directory in _SHARED_MODULE_CANDIDATE_DIRECTORIES:
    if (
        os.path.isdir(_shared_module_candidate_directory)
        and _shared_module_candidate_directory not in sys.path
    ):
        sys.path.insert(0, _shared_module_candidate_directory)

from dotfiles_write_ledger import (  # noqa: E402
    forget_dotfiles_writes,
    recorded_dotfiles_writes,
    session_has_recorded_dotfiles_writes,
)

SHELL_TOOL_NAME = "Bash"
TOOL_NAMES_THAT_EDIT_FILES = frozenset(
    {"Edit", "Write", "MultiEdit", "NotebookEdit", "apply_patch"}
)
TOOL_NAMES_THAT_ONLY_INSPECT = frozenset(
    {"Read", "Grep", "Glob", "Skill", "ToolSearch"}
)
SHELL_COMMAND_NAMES_THAT_COMMIT_OR_REVERT = frozenset({"git", "cd", "rm", "mv"})
SHELL_COMMAND_NAMES_THAT_ONLY_FILTER_OUTPUT = frozenset(
    {"cat", "head", "tail", "grep", "wc", "cut", "echo"}
)


def handle(hook_input: dict):
    session_id = hook_input.get("session_id", "")
    if not session_has_recorded_dotfiles_writes(session_id):
        return None

    uncommitted_entries = _uncommitted_entries_still_recorded_for(session_id)
    if not uncommitted_entries or _tool_call_serves_the_pending_commit(hook_input):
        return None

    from uncommitted_write_notice import notice_to_commit_now

    return notice_to_commit_now(uncommitted_entries)


def _uncommitted_entries_still_recorded_for(session_id: str) -> list[str]:
    from uncommitted_write_status import uncommitted_entries_among

    uncommitted_entries = uncommitted_entries_among(
        recorded_dotfiles_writes(session_id)
    )
    if not uncommitted_entries:
        forget_dotfiles_writes(session_id)
    return uncommitted_entries


def _edit_repairs_a_staged_write(hook_input: dict) -> bool:
    from changed_file_paths import collect_changed_file_paths
    from uncommitted_write_status import is_fully_staged

    edited_paths = collect_changed_file_paths(hook_input)
    return bool(edited_paths) and all(map(is_fully_staged, edited_paths))


def _tool_call_serves_the_pending_commit(hook_input: dict) -> bool:
    from codex_tool_payload import matchable_tool_names

    tool_names = set(matchable_tool_names(hook_input.get("tool_name", "")))
    if tool_names & TOOL_NAMES_THAT_EDIT_FILES:
        return _edit_repairs_a_staged_write(hook_input)
    if tool_names & TOOL_NAMES_THAT_ONLY_INSPECT:
        return True
    if not _is_shell_tool_call(hook_input):
        return False
    tool_input = hook_input.get("tool_input")
    command_text = tool_input.get("command") if isinstance(tool_input, dict) else ""
    return _shell_command_only_commits_or_reverts(str(command_text or ""))


def _is_shell_tool_call(hook_input: dict) -> bool:
    from codex_tool_payload import matchable_tool_names

    return SHELL_TOOL_NAME in matchable_tool_names(hook_input.get("tool_name", ""))


def _shell_command_only_commits_or_reverts(command_text: str) -> bool:
    from shell_command_segment_scanning import HEREDOC_OPENER_PATTERN
    from shell_data_heredoc_bodies import shell_text_outside_data_heredoc_bodies
    from shell_simple_commands import simple_commands_in

    heredoc_delimiters = {
        opener.group(2) for opener in HEREDOC_OPENER_PATTERN.finditer(command_text)
    }
    command_names = [
        _command_name(simple_command)
        for simple_command in simple_commands_in(
            shell_text_outside_data_heredoc_bodies(command_text)
        )
    ]
    invoked_names = {name for name in command_names if name} - heredoc_delimiters
    permitted_names = (
        SHELL_COMMAND_NAMES_THAT_COMMIT_OR_REVERT
        | SHELL_COMMAND_NAMES_THAT_ONLY_FILTER_OUTPUT
    )
    return bool(invoked_names & SHELL_COMMAND_NAMES_THAT_COMMIT_OR_REVERT) and (
        invoked_names <= permitted_names
    )


def _command_name(simple_command: list[str]) -> str:
    for word in simple_command:
        if "=" in word and not word.startswith("=") and "/" not in word.split("=")[0]:
            continue
        return os.path.basename(word)
    return ""
