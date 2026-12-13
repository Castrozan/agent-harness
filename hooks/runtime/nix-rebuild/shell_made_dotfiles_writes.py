from __future__ import annotations

import os

from uncommitted_write_status import uncommitted_paths

SUBMODULE_PATH_DECLARATION_PREFIX = "path = "


def paths_left_uncommitted_since(
    dotfiles_repository: str, started_nanoseconds: int
) -> list[str]:
    working_trees = [dotfiles_repository, *_submodules_of(dotfiles_repository)]
    return [
        uncommitted_path
        for working_tree in working_trees
        for uncommitted_path in uncommitted_paths(
            working_tree, [], ["--ignore-submodules=all"]
        )
        if uncommitted_path not in working_trees
        and _last_change_nanoseconds(uncommitted_path) >= started_nanoseconds
    ]


def _submodules_of(repository: str) -> list[str]:
    try:
        with open(os.path.join(repository, ".gitmodules")) as declarations:
            declared_paths = [
                line.strip()[len(SUBMODULE_PATH_DECLARATION_PREFIX) :]
                for line in declarations
                if line.strip().startswith(SUBMODULE_PATH_DECLARATION_PREFIX)
            ]
    except OSError:
        return []
    return [
        os.path.join(repository, declared_path)
        for declared_path in declared_paths
        if os.path.exists(os.path.join(repository, declared_path, ".git"))
    ]


def _last_change_nanoseconds(path: str) -> int:
    for candidate in (path.rstrip("/"), os.path.dirname(path.rstrip("/"))):
        try:
            return os.lstat(candidate).st_mtime_ns
        except OSError:
            continue
    return 0
