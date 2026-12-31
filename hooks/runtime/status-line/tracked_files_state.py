from __future__ import annotations

import hashlib
import os
import struct

from working_tree_changes import git_files_state
from working_tree_dirt import git_directory_of, is_working_tree

INDEX_HEADER = struct.Struct(">4sII")
READABLE_INDEX_VERSIONS = (2, 3)
MODE_OFFSET = 24
FLAGS_OFFSET = 60
NAME_OFFSET = 62
EXTENDED_FLAG = 0x4000
SUBMODULE_MODE = 0o160000


def tracked_files_state(working_tree: str) -> str | None:
    git_directory = git_directory_of(working_tree)
    own_state = git_files_state(git_directory)
    try:
        with open(os.path.join(git_directory, "index"), "rb") as index_file:
            index = index_file.read()
    except OSError:
        return None
    signature, version, entry_count = INDEX_HEADER.unpack_from(index)
    if signature != b"DIRC" or version not in READABLE_INDEX_VERSIONS:
        return None
    root = os.fsencode(working_tree) + b"/"
    states = [own_state]
    for mode, name in _entries(index, entry_count):
        path = root + name
        if mode == SUBMODULE_MODE:
            states.append(_submodule_state(os.fsdecode(path)))
        else:
            states.append(_file_state(path))
    return hashlib.sha256(repr(states).encode()).hexdigest()


def _entries(index: bytes, entry_count: int):
    start = INDEX_HEADER.size
    for _ in range(entry_count):
        mode = int.from_bytes(index[start + MODE_OFFSET : start + MODE_OFFSET + 4])
        flags = int.from_bytes(index[start + FLAGS_OFFSET : start + NAME_OFFSET])
        name_start = start + NAME_OFFSET + (2 if flags & EXTENDED_FLAG else 0)
        name_end = index.index(b"\0", name_start)
        yield mode, index[name_start:name_end]
        start += (name_end - start + 8) & ~7


def _submodule_state(directory: str) -> list | None:
    if not is_working_tree(directory):
        return None
    return git_files_state(git_directory_of(directory))


def _file_state(path: bytes) -> tuple | None:
    try:
        status = os.lstat(path)
    except OSError:
        return None
    return status.st_ino, status.st_mode, status.st_size, status.st_ctime_ns
