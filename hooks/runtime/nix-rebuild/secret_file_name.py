from __future__ import annotations

import os
import re

SECRET_NAME_PATTERN = re.compile(
    r"\.env(\..+)?|\.netrc|id_(rsa|dsa|ecdsa|ed25519)|credentials\.json"
    r"|.+\.(pem|key|p12|pfx|jks|keystore)"
)
SAMPLE_SUFFIXES = (".example", ".sample", ".template", ".dist", ".defaults")


def may_hold_a_secret(path: str) -> bool:
    name = os.path.basename(path)
    return bool(SECRET_NAME_PATTERN.fullmatch(name)) and not name.endswith(
        SAMPLE_SUFFIXES
    )


def new_secrets_among(working_tree: str, paths: list[str]) -> list[str]:
    suspects = [path for path in paths if may_hold_a_secret(path)]
    if not suspects:
        return []
    from direct_program import DirectProgram
    from git_program import git_program

    listing = DirectProgram(
        [git_program(), "--literal-pathspecs", "-C", working_tree, "ls-files"]
        + ["-z", "--full-name", "--", *suspects]
    )
    _, output, _ = listing.finish()
    tracked_paths = {
        os.path.join(working_tree, name) for name in output.split("\0") if name
    }
    return [path for path in suspects if path not in tracked_paths]
