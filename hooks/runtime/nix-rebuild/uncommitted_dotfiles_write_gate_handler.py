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
    append_dotfiles_write,
    read_and_clear_dotfiles_writes,
    session_has_recorded_dotfiles_writes,
)

SHELL_TOOL_NAME = "Bash"
TOOL_NAMES_THAT_CONTINUE_OR_INSPECT_THE_CHANGE = frozenset(
    {
        "Edit",
        "Write",
        "MultiEdit",
        "NotebookEdit",
        "apply_patch",
        "Read",
        "Grep",
        "Glob",
        "Skill",
        "ToolSearch",
    }
)
SHELL_COMMAND_NAMES_THAT_COMMIT_OR_REVERT = frozenset({"git", "cd", "rm", "mv"})
SHELL_COMMAND_NAMES_THAT_ONLY_FILTER_OUTPUT = frozenset(
    {"head", "tail", "grep", "wc", "cut", "echo"}
)


def handle(hook_input: dict):
    session_id = hook_input.get("session_id", "")
    if not session_has_recorded_dotfiles_writes(session_id):
        return None

    from uncommitted_write_status import uncommitted_entries_among

    written_paths = read_and_clear_dotfiles_writes(session_id)
    uncommitted_entries = uncommitted_entries_among(written_paths)
    if not uncommitted_entries:
        return None
    for written_path in written_paths:
        append_dotfiles_write(session_id, written_path)

    if _tool_call_serves_the_pending_commit(hook_input):
        return None

    from hook_dispatch import HandlerResult

    return HandlerResult(
        decision="deny",
        reason=(
            "This session wrote into the dotfiles checkout and has not committed: "
            f"{', '.join(uncommitted_entries)}. Until these are committed only "
            "further edits, file reads and git commands run. Stage each path by "
            "name and commit it in the repository that owns it; after a submodule "
            "commit, commit the superproject's pointer to it as well. Revert a "
            "write that should not land."
        ),
    )


def _tool_call_serves_the_pending_commit(hook_input: dict) -> bool:
    from codex_tool_payload import matchable_tool_names

    tool_names = set(matchable_tool_names(hook_input.get("tool_name", "")))
    if tool_names & TOOL_NAMES_THAT_CONTINUE_OR_INSPECT_THE_CHANGE:
        return True
    if SHELL_TOOL_NAME not in tool_names:
        return False
    tool_input = hook_input.get("tool_input")
    command_text = tool_input.get("command") if isinstance(tool_input, dict) else ""
    return _shell_command_only_commits_or_reverts(str(command_text or ""))


def _shell_command_only_commits_or_reverts(command_text: str) -> bool:
    from shell_simple_commands import simple_commands_in

    command_names = [
        _command_name(simple_command)
        for simple_command in simple_commands_in(command_text)
    ]
    invoked_names = {name for name in command_names if name}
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
