from __future__ import annotations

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


def notice_to_commit_now(uncommitted_entries: list[str]) -> HandlerResult:
    return HandlerResult(
        decision="deny",
        reason=(
            "This session left uncommitted work in the dotfiles checkout: "
            f"{', '.join(uncommitted_entries)}. Commit it now, before the "
            f"next edit or any other work: {COMMIT_EACH_PATH} "
            "Until then only file reads and git commands run. If git rejects the "
            "commit, or a merge conflicts, that file may be edited to repair it. "
            f"{HAND_BACK_A_FOREIGN_CHANGE}"
        ),
    )


def notice_of_shell_changes(changed_paths: list[str]) -> str:
    return (
        "That command left uncommitted changes in the dotfiles checkout: "
        f"{', '.join(changed_paths)}. Commit them in your next call: "
        f"{COMMIT_EACH_PATH} {HAND_BACK_A_FOREIGN_CHANGE}"
    )


def notice_to_commit_before_stopping(uncommitted_entries: list[str]) -> HandlerResult:
    return HandlerResult(
        decision="block",
        reason=(
            "This session is ending its turn with uncommitted work in the dotfiles "
            f"checkout: {', '.join(uncommitted_entries)}. Commit it first: "
            f"{COMMIT_EACH_PATH} {PIN_AFTER_PUSHING} {HAND_BACK_A_FOREIGN_CHANGE}"
        ),
    )
