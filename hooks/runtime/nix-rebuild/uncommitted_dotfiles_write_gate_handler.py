from __future__ import annotations

import os

from dotfiles_write_ledger import session_has_recorded_dotfiles_writes

SHELL_TOOL_NAME = "Bash"
TOOL_NAMES_THAT_EDIT_FILES = frozenset(
    {"Edit", "Write", "MultiEdit", "NotebookEdit", "apply_patch"}
)
TOOL_NAMES_THAT_ONLY_INSPECT = frozenset(
    {"Read", "Grep", "Glob", "Skill", "ToolSearch"}
)
SHELL_COMMAND_NAMES_THAT_COMMIT_OR_REVERT = frozenset({"git", "cd", "rm", "mv", ":"})
SHELL_COMMAND_NAMES_THAT_ONLY_FILTER_OUTPUT = frozenset(
    {"cat", "head", "tail", "grep", "wc", "cut", "echo"}
)


def handle(hook_input: dict):
    session_id = hook_input.get("session_id", "")
    if not session_has_recorded_dotfiles_writes(session_id):
        return None

    uncommitted_entries = _entries_owed_now(session_id)
    if uncommitted_entries and _hands_back_foreign_changes(
        hook_input, uncommitted_entries
    ):
        uncommitted_entries = _entries_owed_now(session_id)
    if not uncommitted_entries or _tool_call_serves_the_pending_commit(hook_input):
        return None

    from uncommitted_write_notice import notice_to_commit_now

    return notice_to_commit_now(uncommitted_entries)


def _entries_owed_now(session_id: str) -> list[str]:
    from uncommitted_session_work import uncommitted_work_of
    from uncommitted_write_status import is_submodule_pin

    return [
        entry
        for entry in uncommitted_work_of(session_id)
        if not is_submodule_pin(entry)
    ]


def _hands_back_foreign_changes(
    hook_input: dict, uncommitted_entries: list[str]
) -> bool:
    from disowned_changes import disown_paths_named_in

    return disown_paths_named_in(_command_text_of(hook_input), uncommitted_entries)


def _edit_repairs_a_blocked_commit(hook_input: dict) -> bool:
    from changed_file_paths import collect_changed_file_paths
    from uncommitted_write_status import awaits_repair

    edited_paths = collect_changed_file_paths(hook_input)
    return bool(edited_paths) and all(map(awaits_repair, edited_paths))


def _tool_call_serves_the_pending_commit(hook_input: dict) -> bool:
    from codex_tool_payload import matchable_tool_names

    tool_names = set(matchable_tool_names(hook_input.get("tool_name", "")))
    if tool_names & TOOL_NAMES_THAT_EDIT_FILES:
        return _edit_repairs_a_blocked_commit(hook_input)
    if tool_names & TOOL_NAMES_THAT_ONLY_INSPECT:
        return True
    return SHELL_TOOL_NAME in tool_names and _shell_command_only_commits_or_reverts(
        _command_text_of(hook_input)
    )


def _command_text_of(hook_input: dict) -> str:
    tool_input = hook_input.get("tool_input")
    command_text = tool_input.get("command") if isinstance(tool_input, dict) else ""
    return str(command_text or "")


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
