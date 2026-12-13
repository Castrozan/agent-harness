from __future__ import annotations

from hook_dispatch import HandlerResult


def notice_to_commit_now(uncommitted_entries: list[str]) -> HandlerResult:
    return HandlerResult(
        decision="block",
        reason=(
            "This session left uncommitted work in the dotfiles checkout: "
            f"{', '.join(uncommitted_entries)}. Commit it now, before any other "
            "work: finish the edits this change still needs, stage each path by "
            "name and commit it in the repository that owns it; after a submodule "
            "commit, commit the superproject's pointer to it as well. Revert a "
            "write that should not land. Until then only further edits, file "
            "reads and git commands run."
        ),
    )
