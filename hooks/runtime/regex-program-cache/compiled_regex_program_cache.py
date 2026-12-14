from __future__ import annotations

import atexit
import marshal
import os
import sys
import time
from re import _compiler, _parser

import _sre

MAXIMUM_CACHED_PROGRAMS = 4096
SUPERSEDED_CACHE_RETENTION_SECONDS = 7 * 24 * 60 * 60
CODE_UNIT_BYTES = 4
CODE_UNIT_FORMAT = "I"

compile_from_source = _compiler.compile


def regex_program_cache_path():
    cache_home = os.environ.get("XDG_CACHE_HOME") or os.path.join(
        os.path.expanduser("~"), ".cache"
    )
    deployment_directory = os.path.dirname(os.path.realpath(__file__))
    deployment_identity = "-".join(
        (
            os.path.basename(deployment_directory),
            sys.implementation.cache_tag,
            str(_sre.MAGIC),
        )
    )
    return os.path.join(
        cache_home,
        "claude-code-hooks",
        "regex-programs",
        f"{deployment_identity}.marshal",
    )


def remove_superseded_caches(cache_directory, current_cache_path):
    oldest_kept_modification = time.time() - SUPERSEDED_CACHE_RETENTION_SECONDS
    for entry in os.scandir(cache_directory):
        if entry.path == str(current_cache_path) or not entry.name.endswith(".marshal"):
            continue
        remove_expired_cache(entry, oldest_kept_modification)


def remove_expired_cache(entry, oldest_kept_modification):
    try:
        if entry.stat().st_mtime < oldest_kept_modification:
            os.unlink(entry.path)
    except OSError:
        pass


def load_cached_programs(cache_path):
    try:
        with open(cache_path, "rb") as cache_file:
            # The user-controlled hook cache is trusted, like the hook's own code.
            programs = marshal.load(cache_file)  # noqa: S302
    except (OSError, EOFError, ValueError, TypeError):
        return {}
    return programs if isinstance(programs, dict) else {}


def compiled_program_arguments(pattern, flags):
    parsed = _parser.parse(pattern, flags)
    group_index = dict(parsed.state.groupdict)
    index_group = [None] * parsed.state.groups
    for group_name, group_number in group_index.items():
        index_group[group_number] = group_name
    return (
        pattern,
        int(flags | parsed.state.flags),
        b"".join(
            operation.to_bytes(CODE_UNIT_BYTES, sys.byteorder)
            for operation in _compiler._code(parsed, flags)
        ),
        parsed.state.groups - 1,
        group_index,
        tuple(index_group),
    )


def compile_program(arguments):
    pattern, flags, encoded_code, groups, group_index, index_group = arguments
    code = memoryview(encoded_code).cast(CODE_UNIT_FORMAT).tolist()
    return _sre.compile(pattern, flags, code, groups, group_index, index_group)


class CompiledRegexProgramCache:
    def __init__(self, cache_path):
        self.cache_path = cache_path
        self.programs = load_cached_programs(cache_path)
        self.has_new_programs = False

    def compile(self, pattern, flags=0):
        if not isinstance(pattern, (str, bytes)) or flags & _compiler.SRE_FLAG_DEBUG:
            return compile_from_source(pattern, flags)
        key = (pattern, int(flags))
        cached = self.cached_program(key)
        if cached is not None:
            return cached
        arguments = compiled_program_arguments(pattern, flags)
        if len(self.programs) < MAXIMUM_CACHED_PROGRAMS:
            self.programs[key] = arguments
            self.has_new_programs = True
        return compile_program(arguments)

    def cached_program(self, key):
        cached_arguments = self.programs.get(key)
        if cached_arguments is not None:
            try:
                return compile_program(cached_arguments)
            except (TypeError, ValueError, RuntimeError):
                del self.programs[key]
        return None

    def persist(self):
        if not self.has_new_programs:
            return
        cache_directory = os.path.dirname(self.cache_path)
        merged_programs = {**load_cached_programs(self.cache_path), **self.programs}
        temporary_path = f"{self.cache_path}.{os.getpid()}.tmp"
        try:
            os.makedirs(cache_directory, exist_ok=True)
            try:
                with open(temporary_path, "xb") as temporary_file:
                    marshal.dump(merged_programs, temporary_file)
            except BaseException:
                if os.path.exists(temporary_path):
                    os.unlink(temporary_path)
                raise
            os.replace(temporary_path, self.cache_path)
            remove_superseded_caches(cache_directory, self.cache_path)
        except OSError:
            return


def install():
    if isinstance(
        getattr(_compiler.compile, "__self__", None), CompiledRegexProgramCache
    ):
        return
    cache = CompiledRegexProgramCache(regex_program_cache_path())
    _compiler.compile = cache.compile
    atexit.register(cache.persist)
