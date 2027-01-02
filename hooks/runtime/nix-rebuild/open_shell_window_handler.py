from __future__ import annotations


def handle(hook_input: dict) -> None:
    from read_only_shell_command import changes_no_file

    if changes_no_file(str(hook_input["tool_input"].get("command", ""))):
        return
    from named_repositories import dirty_paths_before, working_trees_named_by
    from shell_command_windows import open_window

    working_trees = working_trees_named_by(hook_input)
    open_window(hook_input, working_trees, dirty_paths_before(working_trees))
