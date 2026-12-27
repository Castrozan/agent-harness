from __future__ import annotations

import os
import re

from hook_dispatch import HandlerResult

WITHOUT_ASSIGNEE_OVERRIDE_SENTINEL = "MERGE_REQUEST_WITHOUT_ASSIGNEE_SANCTIONED=1"
MERGE_REQUEST_ASSIGNEE_REFERENCE_FILE_PATH = "~/.claude/hooks/merge-request-assignee.md"
CREATION_VOCABULARY_PATTERN = re.compile(r"\bmr\b|merge_requests")


def build_denial_reason(creation_form) -> str:
    from guarded_gitlab_target import guarded_gitlab_host

    return (
        f"BLOCKED (Bash): {creation_form.opened_request} on {guarded_gitlab_host()} "
        f"with no assignee. "
        f"{creation_form.remedy} and run it again; read "
        f"{MERGE_REQUEST_ASSIGNEE_REFERENCE_FILE_PATH} for the other forms and "
        f"the override."
    )


def _unassigned_guarded_creation_form_in(command, session_directory):
    from guarded_gitlab_target import creation_targets_guarded_gitlab
    from merge_request_creation_forms import creation_form_missing_an_assignee
    from shell_command_wrappers import words_after_command_wrappers
    from shell_data_heredoc_bodies import shell_text_outside_data_heredoc_bodies
    from shell_simple_commands import simple_commands_in

    simple_commands = simple_commands_in(
        shell_text_outside_data_heredoc_bodies(command)
    )
    for creation_position, simple_command_words in enumerate(simple_commands):
        creation_form = creation_form_missing_an_assignee(
            words_after_command_wrappers(simple_command_words), command
        )
        if creation_form is None:
            continue
        if creation_targets_guarded_gitlab(
            creation_form, simple_commands, creation_position, session_directory
        ):
            return creation_form
    return None


def _bash_command_of(hook_input):
    if hook_input.get("tool_name", "") != "Bash":
        return ""
    return (hook_input.get("tool_input", {}) or {}).get("command", "") or ""


def _may_open_an_unassigned_request(command):
    return (
        bool(CREATION_VOCABULARY_PATTERN.search(command))
        and WITHOUT_ASSIGNEE_OVERRIDE_SENTINEL not in command
    )


def handle(hook_input):
    command = _bash_command_of(hook_input)
    if not _may_open_an_unassigned_request(command):
        return None
    creation_form = _unassigned_guarded_creation_form_in(
        command, hook_input.get("cwd") or os.getcwd()
    )
    if creation_form is None:
        return None
    reason = build_denial_reason(creation_form)
    return HandlerResult(decision="deny", reason=reason, system_message=reason)
