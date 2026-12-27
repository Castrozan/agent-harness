from __future__ import annotations


def handle(hook_input: dict) -> None:
    from read_only_shell_command import changes_no_file
    from shell_command_windows import open_window

    if not changes_no_file(str(hook_input["tool_input"].get("command", ""))):
        open_window(hook_input)
