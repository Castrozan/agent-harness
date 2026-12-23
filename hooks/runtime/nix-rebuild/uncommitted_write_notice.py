from __future__ import annotations

from hook_dispatch import HandlerResult


def notice_to_commit_now(uncommitted_entries: list[str]) -> HandlerResult:
    return HandlerResult(
        decision="block",
        reason=(
            "This session left uncommitted work in the dotfiles checkout: "
            f"{', '.join(uncommitted_entries)}. Commit it now, before the "
            "next edit or any other work: stage each path by name and commit it in "
            "the repository that owns it. Revert a write that should not land. "
            "Until then only file reads and git commands run. If git rejects the "
            "commit, the staged file may be edited to repair it."
        ),
    )
