from __future__ import annotations

import os

from hook_dispatch import HandlerResult

HAND_BACK_A_FOREIGN_CHANGE = (
    "If the diff shows a path was changed by someone else, leave it alone and run "
    "`: not-mine PATH` to stop being asked about it."
)
COMMIT_EACH_PATH = (
    "stage each path by name and commit it in the repository that owns it. Revert "
    "a write that should not land."
)
PIN_AFTER_PUSHING = (
    "For a submodule directory, push the submodule first, then commit its new "
    "pin in the parent."
)


MOST_PATHS_LISTED = 10


def notice_to_commit_now(uncommitted_entries: list[str]) -> HandlerResult:
    return HandlerResult(
        decision="deny",
        reason=(
            "This session left uncommitted work: "
            f"{_listed(uncommitted_entries)}. Commit it now, before the "
            f"next edit or any other work: {COMMIT_EACH_PATH} "
            "Until then only file reads and git commands run. If git rejects the "
            "commit, or a merge conflicts, that file may be edited to repair it. "
            f"{HAND_BACK_A_FOREIGN_CHANGE}"
        ),
    )


def notice_of_shell_changes(changed_paths: list[str]) -> str:
    return (
        "That command left uncommitted changes: "
        f"{_listed(changed_paths)}. Commit them in your next call: "
        f"{COMMIT_EACH_PATH} {HAND_BACK_A_FOREIGN_CHANGE}"
    )


def notice_to_commit_before_stopping(uncommitted_entries: list[str]) -> HandlerResult:
    return HandlerResult(
        decision="block",
        reason=(
            "This session is ending its turn with uncommitted work: "
            f"{_listed(uncommitted_entries)}. Commit it first: "
            f"{COMMIT_EACH_PATH} {PIN_AFTER_PUSHING} {HAND_BACK_A_FOREIGN_CHANGE}"
        ),
    )


def notice_of_automatic_commit(working_tree: str, paths: list[str]) -> str:
    names = [os.path.relpath(path, working_tree) for path in paths]
    return f"Committed by itself: {_listed(names)}."


def notice_of_earlier_work(paths: set[str]) -> str:
    if not paths:
        return ""
    names = _listed(sorted(map(os.path.basename, paths)))
    return f"Earlier uncommitted changes in {names} went into that commit too."


def notice_of_refused_commit(paths: list[str], failure: str) -> str:
    return (
        f"The automatic commit of {_listed(paths)} was refused. Repair the cause and "
        f"commit in your next call: {failure}"
    )


def notice_of_new_files(new_paths: list[str]) -> str:
    return (
        f"Left uncommitted: {_listed(new_paths)}. Commit, ignore or delete each "
        "before your turn ends."
    )


def notice_of_possible_secrets(paths: list[str]) -> str:
    return (
        f"Left uncommitted, because the name suggests a secret: {_listed(paths)}. "
        "Ignore it, or commit it yourself if it holds none, before your turn ends."
    )


def _listed(paths: list[str]) -> str:
    listed_paths = ", ".join(paths[:MOST_PATHS_LISTED])
    other_path_count = len(paths) - MOST_PATHS_LISTED
    if other_path_count <= 0:
        return listed_paths
    return f"{listed_paths} and {other_path_count} more"
