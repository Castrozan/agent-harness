from __future__ import annotations

import os

from changed_file_paths import collect_changed_file_paths
from hook_dispatch import HandlerResult
from worked_repository import is_busy_with_an_operation, is_inside_a_repository


def handle(hook_input: dict) -> HandlerResult | None:
    edited_paths = [
        path
        for path in collect_changed_file_paths(hook_input)
        if is_inside_a_repository(path)
    ]
    if not edited_paths:
        return None

    from clean_before_edit_marker import forget_clean_before_edit
    from known_dirty_paths import forget_paths
    from uncommitted_write_status import uncommitted_entries_by_working_tree

    session_id = hook_input.get("session_id", "")
    dirty_before_edit = {
        os.path.realpath(path)
        for path in edited_paths
        if not forget_clean_before_edit(session_id, path)
    }
    entries_by_working_tree = {
        working_tree: entries
        for working_tree, entries in uncommitted_entries_by_working_tree(
            edited_paths
        ).items()
        if not is_busy_with_an_operation(working_tree)
    }
    if not entries_by_working_tree:
        forget_paths(edited_paths)
        return None
    notices = []
    for working_tree, entries in entries_by_working_tree.items():
        earlier_work = dirty_before_edit.intersection(entries)
        notices += _commit(session_id, working_tree, entries, earlier_work)
    context = " ".join(filter(None, notices))
    return HandlerResult(additional_context=context) if context else None


def _commit(
    session_id: str, working_tree: str, entries: list[str], earlier_work: set[str]
) -> list[str]:
    from automatic_commit import commit_paths
    from secret_file_name import new_secrets_among
    from session_write_ledger import let_wait_for_the_stop
    from shared_branch import belongs_to_others
    from uncommitted_write_notice import (
        notice_of_earlier_work,
        notice_of_possible_secrets,
    )

    if earlier_work and belongs_to_others(working_tree):
        return [
            _left_for_the_agent(
                entries,
                "it already held uncommitted changes before this edit, possibly a "
                "peer's. Check the diff and commit only what is yours",
            )
        ]
    notices = []
    secrets = new_secrets_among(working_tree, entries)
    if secrets:
        let_wait_for_the_stop(session_id, secrets)
        notices.append(notice_of_possible_secrets(secrets))
    paths = [entry for entry in entries if entry not in secrets]
    if not paths:
        return notices
    outcome = commit_paths(session_id, working_tree, paths)
    if outcome.failure:
        explanation = (
            f"it was refused. Repair the cause and commit by hand: {outcome.failure}"
        )
        return [*notices, _left_for_the_agent(paths, explanation)]
    return [*notices, outcome.advice, notice_of_earlier_work(earlier_work)]


def _left_for_the_agent(paths: list[str], explanation: str) -> str:
    return f"The automatic commit skipped {', '.join(paths)}: {explanation}"
