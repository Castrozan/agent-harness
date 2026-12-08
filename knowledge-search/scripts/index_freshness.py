import hashlib
import os
from pathlib import Path

MARKDOWN_SUFFIX = ".md"
EXCLUDED_DIRECTORY_NAMES = frozenset({"node_modules", "vendor", "dist", "build"})


def is_hidden(name):
    return name.startswith(".")


def is_scanned_directory(name):
    return not is_hidden(name) and name not in EXCLUDED_DIRECTORY_NAMES


def is_indexed_markdown(path, relative_path, ignored_relative_paths):
    return (
        path.name.endswith(MARKDOWN_SUFFIX)
        and not is_hidden(path.name)
        and relative_path not in ignored_relative_paths
        and not path.is_symlink()
    )


def indexed_files(root, ignored_relative_paths):
    for directory, directory_names, file_names in os.walk(root):
        directory_names[:] = sorted(filter(is_scanned_directory, directory_names))
        for file_name in sorted(file_names):
            path = Path(directory, file_name)
            relative_path = path.relative_to(root).as_posix()
            if is_indexed_markdown(path, relative_path, ignored_relative_paths):
                yield relative_path, path


def fingerprint(collections):
    digest = hashlib.sha256()
    for name in sorted(collections):
        collection = collections[name]
        for relative_path, path in indexed_files(
            collection["path"], frozenset(collection["ignoredRelativePaths"])
        ):
            try:
                status = path.stat()
            except FileNotFoundError:
                continue
            digest.update(
                f"{name}\0{relative_path}\0{status.st_mtime_ns}\0{status.st_size}\n".encode()
            )
    return digest.hexdigest()
