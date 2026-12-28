from __future__ import annotations

import os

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
    return _commit_each(session_id, entries_by_working_tree)


def _commit_each(session_id: str, entries_by_working_tree: dict[str, list[str]]):
    from dotfiles_edit_commit import commit_failure_for
    from finished_commits import remember_edit_commit

    for working_tree, entries in entries_by_working_tree.items():
        failure = commit_failure_for(working_tree, entries)
        if failure:
            return _left_for_the_agent(
                {working_tree: entries},
                f"git refused it. Repair the file and commit it by hand: {failure}",
            )
        _settle_committed(session_id, working_tree, entries)
        remember_edit_commit(session_id, working_tree, entries[0])
    return None


def _settle_committed(session_id: str, working_tree: str, entries: list[str]) -> None:
    from dotfiles_write_ledger import append_dotfiles_write
    from known_dirty_paths import forget_paths, record_author

    forget_paths(entries)
    if _is_submodule(working_tree):
        append_dotfiles_write(session_id, working_tree)
        record_author(session_id, [working_tree])


def _is_submodule(working_tree: str) -> bool:
    git_entry = os.path.join(working_tree, ".git")
    if os.path.isdir(git_entry):
        return False
    with open(git_entry) as pointer:
        git_directory = pointer.read()
    return git_directory.rfind("/modules/") > git_directory.rfind("/worktrees/")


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
