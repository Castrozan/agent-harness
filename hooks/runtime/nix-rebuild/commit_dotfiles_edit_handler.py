from __future__ import annotations

from changed_file_paths import collect_changed_file_paths
from hook_dispatch import HandlerResult
from nix_file_location import is_inside_dotfiles_repository


def handle(hook_input: dict) -> HandlerResult | None:
    edited_paths = [
        path
        for path in collect_changed_file_paths(hook_input)
        if is_inside_dotfiles_repository(path)
    ]
    if not edited_paths:
        return None

    from clean_before_edit_marker import forget_clean_before_edit
    from uncommitted_write_status import uncommitted_entries_by_working_tree

    session_id = hook_input.get("session_id", "")
    paths_clean_before_edit = [
        path for path in edited_paths if forget_clean_before_edit(session_id, path)
    ]
    entries_by_working_tree = uncommitted_entries_by_working_tree(edited_paths)
    if not entries_by_working_tree:
        return None
    if len(paths_clean_before_edit) < len(edited_paths):
        return _left_for_the_agent(
            entries_by_working_tree,
            "it already held uncommitted changes before this edit, possibly a "
            "peer's. Check the diff and commit only what is yours",
        )
    return _commit_each(entries_by_working_tree)


def _commit_each(entries_by_working_tree: dict[str, list[str]]):
    from dotfiles_edit_commit import commit_failure_for

    for working_tree, entries in entries_by_working_tree.items():
        failure = commit_failure_for(working_tree, entries)
        if failure:
            return _left_for_the_agent(
                {working_tree: entries},
                f"git refused it. Repair the file and commit it by hand: {failure}",
            )
    return None


def _left_for_the_agent(
    entries_by_working_tree: dict[str, list[str]], explanation: str
) -> HandlerResult:
    uncommitted_paths = ", ".join(
        entry for entries in entries_by_working_tree.values() for entry in entries
    )
    return HandlerResult(
        additional_context=(
            f"The automatic commit skipped {uncommitted_paths}: {explanation}"
        )
    )
