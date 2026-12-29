from __future__ import annotations

import os

from hook_dispatch import HandlerResult
from nix_rebuild_ledger import read_and_clear_changed_nix_files
from nix_rebuild_obligation import uncommitted_nix_files


def handle(hook_input: dict):
    if hook_input.get("stop_hook_active"):
        return None

    uncommitted = uncommitted_nix_files(
        read_and_clear_changed_nix_files(hook_input.get("session_id", ""))
    )
    if not uncommitted:
        return None

    file_names = ", ".join(sorted({os.path.basename(path) for path in uncommitted}))
    return HandlerResult(
        decision="block",
        reason=(
            f"Nix files changed this turn ({file_names}) are still uncommitted, so "
            "they cannot go live. Stage each by path, commit, push, run `rebuild` "
            "once and end your turn: you are messaged if it fails."
        ),
    )
