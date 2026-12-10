import hashlib
import os

MARKDOWN_SUFFIX = ".md"
EXCLUDED_DIRECTORY_NAMES = frozenset({"node_modules", "vendor", "dist", "build"})


def is_hidden(name):
    return name.startswith(".")


def is_scanned_directory(name):
    return not is_hidden(name) and name not in EXCLUDED_DIRECTORY_NAMES


def is_indexed_name(name):
    return name.endswith(MARKDOWN_SUFFIX) and not is_hidden(name)


def markdown_paths(root):
    for directory, directory_names, file_names in os.walk(root):
        directory_names[:] = sorted(filter(is_scanned_directory, directory_names))
        for file_name in sorted(filter(is_indexed_name, file_names)):
            yield os.path.join(directory, file_name)


def indexed_files(root, ignored_relative_paths):
    for path in markdown_paths(root):
        relative_path = os.path.relpath(path, root)
        if relative_path not in ignored_relative_paths and not os.path.islink(path):
            yield relative_path, path


def fingerprint(collections):
    digest = hashlib.sha256()
    for name in sorted(collections):
        collection = collections[name]
        for relative_path, path in indexed_files(
            collection["path"], frozenset(collection["ignoredRelativePaths"])
        ):
            try:
                status = os.stat(path)
            except FileNotFoundError:
                continue
            digest.update(
                f"{name}\0{relative_path}\0{status.st_mtime_ns}\0{status.st_size}\n".encode()
            )
    return digest.hexdigest()
