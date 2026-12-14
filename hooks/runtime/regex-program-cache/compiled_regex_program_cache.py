from __future__ import annotations

import atexit
import hashlib
import os
import pickle
import sys
import tempfile
from re import _compiler, _parser

import _sre

MAXIMUM_CACHED_PROGRAMS = 4096

compile_from_source = _compiler.compile


def regex_program_cache_path():
    cache_home = os.environ.get("XDG_CACHE_HOME") or os.path.join(
        os.path.expanduser("~"), ".cache"
    )
    interpreter_identity = hashlib.sha256(
        f"{os.path.realpath(sys.executable)}\0{sys.version}\0{_sre.MAGIC}".encode()
    ).hexdigest()[:16]
    return os.path.join(
        cache_home,
        "claude-code-hooks",
        "regex-programs",
        f"{interpreter_identity}.pickle",
    )


def load_cached_programs(cache_path):
    try:
        with open(cache_path, "rb") as cache_file:
            programs = pickle.load(cache_file)
    except (OSError, pickle.PickleError, EOFError, ValueError, TypeError):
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
        [int(operation) for operation in _compiler._code(parsed, flags)],
        parsed.state.groups - 1,
        group_index,
        tuple(index_group),
    )


class CompiledRegexProgramCache:
    def __init__(self, cache_path):
        self.cache_path = cache_path
        self.programs = load_cached_programs(cache_path)
        self.has_new_programs = False

    def compile(self, pattern, flags=0):
        if not isinstance(pattern, (str, bytes)) or flags & _compiler.SRE_FLAG_DEBUG:
            return compile_from_source(pattern, flags)
        key = (pattern, int(flags))
        cached_arguments = self.programs.get(key)
        if cached_arguments is not None:
            try:
                return _sre.compile(*cached_arguments)
            except (TypeError, ValueError, RuntimeError):
                del self.programs[key]
        arguments = compiled_program_arguments(pattern, flags)
        if len(self.programs) < MAXIMUM_CACHED_PROGRAMS:
            self.programs[key] = arguments
            self.has_new_programs = True
        return _sre.compile(*arguments)

    def persist(self):
        if not self.has_new_programs:
            return
        cache_directory = os.path.dirname(self.cache_path)
        merged_programs = {**load_cached_programs(self.cache_path), **self.programs}
        try:
            os.makedirs(cache_directory, exist_ok=True)
            with tempfile.NamedTemporaryFile(
                dir=cache_directory, suffix=".tmp", delete=False
            ) as temporary_file:
                try:
                    pickle.dump(
                        merged_programs, temporary_file, pickle.HIGHEST_PROTOCOL
                    )
                except BaseException:
                    os.unlink(temporary_file.name)
                    raise
            os.replace(temporary_file.name, self.cache_path)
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
