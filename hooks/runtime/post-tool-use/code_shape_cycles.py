from __future__ import annotations

import os
import re
import shutil
import tempfile
from pathlib import Path

from code_shape_analyzers import ShapeFinding, biome_findings
from code_shape_git import committed_contents, git_output

CYCLE_RULE = "noImportCycles"
MAXIMUM_MIRRORED_FILES = 5000
MIRRORED_FILE = re.compile(
    r"\.(?:[mc]?[jt]s|[jt]sx)$|(?:^|/)(?:tsconfig[^/]*|package)\.json$"
)

IMPORTED_MODULE = re.compile(rb"""\b(?:from|import|require)\s*\(?\s*["']([^"']+)["']""")


def _adds_an_import(file_path: Path) -> bool:
    committed = set(IMPORTED_MODULE.findall(committed_contents(file_path)))
    return not committed.issuperset(IMPORTED_MODULE.findall(file_path.read_bytes()))


def _mirrored_files(repository: Path) -> list[str]:
    listed = git_output(
        repository, "ls-files", "-z", "--cached", "--others", "--exclude-standard"
    )
    names = os.fsdecode(listed).split("\0")
    return [
        name
        for name in names
        if MIRRORED_FILE.search(name) and (repository / name).is_file()
    ]


def _mirror(repository: Path, names: list[str], destination: Path) -> None:
    for name in names:
        target = destination / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(repository / name, target)


def _import_cycles(directory: Path, name: str) -> list[ShapeFinding]:
    return biome_findings(directory, "suspicious", {CYCLE_RULE: "error"}, name)


def _cycles_around_edit(
    file_path: Path, name: str, directory: Path
) -> tuple[list[ShapeFinding], list[ShapeFinding]]:
    after = _import_cycles(directory, name)
    if not after:
        return [], []
    (directory / name).write_bytes(committed_contents(file_path))
    return _import_cycles(directory, name), after


def import_cycles_before_and_after(
    file_path: Path,
) -> tuple[list[ShapeFinding], list[ShapeFinding]]:
    if not _adds_an_import(file_path):
        return [], []
    top_level = git_output(file_path.parent, "rev-parse", "--show-toplevel")
    repository = Path(os.fsdecode(top_level).strip())
    names = _mirrored_files(repository)
    name = os.path.relpath(file_path.resolve(), repository.resolve())
    if name not in names or len(names) > MAXIMUM_MIRRORED_FILES:
        return [], []
    with tempfile.TemporaryDirectory() as temporary_directory:
        directory = Path(temporary_directory)
        _mirror(repository, names, directory)
        return _cycles_around_edit(file_path, name, directory)
