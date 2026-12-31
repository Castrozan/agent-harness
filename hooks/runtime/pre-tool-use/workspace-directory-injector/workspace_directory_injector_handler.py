from __future__ import annotations

import os
import shlex

from hook_dispatch import HandlerResult

WORKSPACE_STATE_FILE_ENVIRONMENT_VARIABLE = "CLAUDE_CODE_WORKSPACE_STATE_FILE"


def workspace_state_file_path():
    return os.environ.get(
        WORKSPACE_STATE_FILE_ENVIRONMENT_VARIABLE,
        os.path.join(
            os.environ.get("XDG_STATE_HOME") or os.path.expanduser("~/.local/state"),
            "agent-hooks",
            "workspace-cwd",
        ),
    )


def read_target_workspace_directory():
    try:
        with open(workspace_state_file_path()) as workspace_state_file:
            recorded_directory = workspace_state_file.read().strip()
    except OSError:
        return None
    if not recorded_directory:
        return None
    target = os.path.expanduser(recorded_directory)
    if not os.path.isdir(target):
        return None
    return os.path.realpath(target)


def build_workspace_environment_prefix(workspace_directory):
    quoted_directory = shlex.quote(workspace_directory)
    return (
        f"cd {quoted_directory}"
        ' && { eval "$(direnv export bash 2>/dev/null)" 2>/dev/null || true; }'
    )


def handle(hook_input):
    target_directory = read_target_workspace_directory()
    if not target_directory:
        return None
    original_command = hook_input.get("tool_input", {}).get("command", "")
    if not original_command:
        return None
    workspace_prefix = build_workspace_environment_prefix(target_directory)
    modified_command = f"{workspace_prefix} && {original_command}"
    return HandlerResult(decision="allow", updated_input={"command": modified_command})
