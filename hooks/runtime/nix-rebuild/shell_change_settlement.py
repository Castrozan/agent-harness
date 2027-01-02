from __future__ import annotations

import os

from known_dirty_paths import record_author
from named_repositories import main_checkout_trees
from read_only_shell_command import only_git_changes_files
from secret_file_name import may_hold_a_secret
from session_write_ledger import (
    append_session_write,
    let_wait_for_the_stop,
    paths_waiting_for_the_stop,
)
from shell_change_attribution import ShellChange, changes_left_to
from shell_command_windows import NAMES_THE_PATH, POINTS_ELSEWHERE, ShellWindow
from uncommitted_write_notice import (
    notice_of_automatic_commit,
    notice_of_earlier_work,
    notice_of_new_files,
    notice_of_possible_secrets,
    notice_of_refused_commit,
    notice_of_shell_changes,
)
from uncommitted_write_status import is_submodule_pin
from working_trees_now import WorkingTreesNow

LARGEST_COMMITTED_FILE_BYTES = 1_000_000
BYTES_THAT_SHOW_A_BINARY_FILE = 8000
MOST_FILES_A_COMMAND_IS_ASKED_ABOUT = 50
OUTPUT_SUFFIXES = (".log", ".out", ".err", ".tmp", ".bak", ".orig", ".pid")
COMMITTED, OWED_NOW, OWED_AT_STOP, LEFT_ALONE = range(4)


def settle_changes_left_to(window: ShellWindow, now: WorkingTreesNow) -> str:
    changes = changes_left_to(window, now)
    if not changes:
        return ""
    paths_by_fate = _paths_by_fate(window, changes)
    if paths_by_fate[COMMITTED]:
        now.look_again()
    notices = _commit_each(window.session_id, changes, paths_by_fate[COMMITTED])
    owed_now = paths_by_fate[OWED_NOW]
    _owe(window.session_id, owed_now)
    if owed_now:
        notices.append(notice_of_shell_changes(owed_now))
    owed_at_stop = paths_by_fate[OWED_AT_STOP]
    if len(owed_at_stop) <= MOST_FILES_A_COMMAND_IS_ASKED_ABOUT:
        _owe(window.session_id, owed_at_stop)
        let_wait_for_the_stop(window.session_id, owed_at_stop)
    secrets = [path for path in owed_at_stop if may_hold_a_secret(path)]
    if secrets:
        notices.append(notice_of_possible_secrets(secrets))
    others = [
        path
        for path in owed_at_stop
        if path not in secrets and not is_submodule_pin(path)
    ]
    if others:
        notices.append(notice_of_new_files(others))
    return " ".join(filter(None, notices))


def _commit_each(
    session_id: str, changes: list[ShellChange], committed_paths: list[str]
) -> list[str]:
    if not committed_paths:
        return []
    from automatic_commit import commit_paths

    own_waiting_paths = paths_waiting_for_the_stop(session_id)
    earlier_work = {change.path for change in changes if change.was_dirty}
    earlier_work.difference_update(own_waiting_paths)
    paths_by_tree: dict[str, list[str]] = {}
    for change in changes:
        if change.path in committed_paths:
            paths_by_tree.setdefault(change.working_tree, []).append(change.path)
    notices = []
    for working_tree, paths in paths_by_tree.items():
        outcome = commit_paths(
            session_id, working_tree, paths, keeps_private_words_out=True
        )
        if outcome.failure:
            _owe(session_id, paths)
            notices.append(notice_of_refused_commit(paths, outcome.failure))
        else:
            notices.append(notice_of_automatic_commit(working_tree, paths))
            notices.append(notice_of_earlier_work(earlier_work.intersection(paths)))
            notices.append(outcome.advice)
    return notices


def _owe(session_id: str, paths: list[str]) -> None:
    if paths:
        record_author(session_id, paths)
    for path in paths:
        append_session_write(session_id, path)


def _paths_by_fate(
    window: ShellWindow, changes: list[ShellChange]
) -> dict[int, list[str]]:
    from shared_branch import belongs_to_others

    main_trees = main_checkout_trees()
    is_left_to_git = only_git_changes_files(window.command)
    own_waiting_paths = set(paths_waiting_for_the_stop(window.session_id))
    moved_names = {
        os.path.basename(change.path)
        for change in changes
        if not os.path.lexists(change.path)
    }
    paths_by_fate: dict[int, list[str]] = {
        fate: [] for fate in (COMMITTED, OWED_NOW, OWED_AT_STOP, LEFT_ALONE)
    }
    for change in changes:
        is_in_main_checkout = change.working_tree in main_trees
        may_share_earlier_work = (
            change.was_dirty
            and change.path not in own_waiting_paths
            and belongs_to_others(change.working_tree)
        )
        is_deliberate = os.path.basename(change.path) in moved_names or (
            change.claim == NAMES_THE_PATH and not _looks_like_output(change.path)
        )
        if is_submodule_pin(change.path):
            fate = OWED_AT_STOP if is_in_main_checkout else LEFT_ALONE
        elif change.is_new and change.is_contested and not is_deliberate:
            fate = LEFT_ALONE
        elif (
            is_left_to_git or may_share_earlier_work or change.claim == POINTS_ELSEWHERE
        ):
            fate = OWED_NOW
        elif change.is_new and may_hold_a_secret(change.path):
            fate = OWED_AT_STOP
        elif change.is_new and not is_deliberate:
            fate = LEFT_ALONE if _looks_like_output(change.path) else OWED_AT_STOP
            fate = OWED_NOW if is_in_main_checkout else fate
        else:
            fate = OWED_AT_STOP if _is_large(change.path) else COMMITTED
        paths_by_fate[fate].append(change.path)
    return paths_by_fate


def _looks_like_output(path: str) -> bool:
    return path.endswith(OUTPUT_SUFFIXES) or _is_large(path) or _is_binary(path)


def _is_large(path: str) -> bool:
    try:
        return os.lstat(path).st_size > LARGEST_COMMITTED_FILE_BYTES
    except OSError:
        return False


def _is_binary(path: str) -> bool:
    try:
        with open(path, "rb") as opened:
            return b"\0" in opened.read(BYTES_THAT_SHOW_A_BINARY_FILE)
    except OSError:
        return False
