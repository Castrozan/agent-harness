import atexit
import marshal
import os
import sys
import time

import _sre

MAXIMUM_CACHED_PROGRAMS = 4096
CODE_UNIT_BYTES = 4
CODE_UNIT_FORMAT = "I"

NOFLAG = 0
I = IGNORECASE = 2
L = LOCALE = 4
M = MULTILINE = 8
S = DOTALL = 16
U = UNICODE = 32
X = VERBOSE = 64
DEBUG = 128
A = ASCII = 256

__path__ = []

special_character_escapes = {
    code_point: "\\" + chr(code_point) for code_point in b"()[]{}?*+-|^$\\.&~# \t\n\r\v\f"
}


def __getattr__(name):
    if name == "error":
        from re._constants import error

        return error
    if name == "Pattern":
        return type(compile(""))
    if name == "Match":
        return type(compile("").match(""))
    raise AttributeError(f"module 're' has no attribute {name!r}")


def program_cache_path():
    cache_home = os.environ.get("XDG_CACHE_HOME") or os.path.join(
        os.path.expanduser("~"), ".cache"
    )
    return os.path.join(
        cache_home,
        "claude-code-hooks",
        "regex-programs",
        f"{sys.implementation.cache_tag}-{_sre.MAGIC}.marshal",
    )


def load_program_cache():
    try:
        with open(program_cache_path(), "rb") as cache_file:
            programs = marshal.loads(cache_file.read())
    except (OSError, EOFError, ValueError, TypeError):
        return {}
    return programs if isinstance(programs, dict) else {}


programs_by_pattern = load_program_cache()
patterns_in_process = {}
new_programs_by_pattern = {}


def persist_new_programs():
    if not new_programs_by_pattern:
        return
    cache_path = program_cache_path()
    temporary_path = f"{cache_path}.{os.getpid()}.{time.monotonic_ns()}.tmp"
    merged_programs = {**load_program_cache(), **new_programs_by_pattern}
    if len(merged_programs) > MAXIMUM_CACHED_PROGRAMS:
        merged_programs = new_programs_by_pattern
    try:
        os.makedirs(os.path.dirname(cache_path), exist_ok=True)
        with open(temporary_path, "xb") as temporary_file:
            temporary_file.write(marshal.dumps(merged_programs))
        os.replace(temporary_path, cache_path)
    except OSError:
        if os.path.exists(temporary_path):
            os.unlink(temporary_path)


atexit.register(persist_new_programs)


def compile_program(pattern, flags):
    from re import _compiler, _parser

    parsed = _parser.parse(pattern, flags)
    group_index = parsed.state.groupdict
    index_group = [None] * parsed.state.groups
    for group_name, group_number in group_index.items():
        index_group[group_number] = group_name
    return (
        flags | parsed.state.flags,
        b"".join(
            operation.to_bytes(CODE_UNIT_BYTES, sys.byteorder)
            for operation in _compiler._code(parsed, flags)
        ),
        parsed.state.groups - 1,
        dict(group_index),
        tuple(index_group),
    )


def pattern_from_program(pattern, program):
    flags, encoded_code, groups, group_index, index_group = program
    code = memoryview(encoded_code).cast(CODE_UNIT_FORMAT).tolist()
    return _sre.compile(pattern, flags, code, groups, group_index, index_group)


def compile(pattern, flags=0):
    if not isinstance(pattern, (str, bytes)):
        if flags:
            raise ValueError("cannot process flags argument with a compiled pattern")
        if not hasattr(pattern, "fullmatch"):
            raise TypeError("first argument must be string or compiled pattern")
        return pattern
    key = (pattern, int(flags))
    compiled_pattern = patterns_in_process.get(key)
    if compiled_pattern is None:
        program = programs_by_pattern.get(key)
        try:
            compiled_pattern = pattern_from_program(pattern, program)
        except (TypeError, ValueError, RuntimeError, OverflowError):
            program = compile_program(*key)
            new_programs_by_pattern[key] = program
            compiled_pattern = pattern_from_program(pattern, program)
        patterns_in_process[key] = compiled_pattern
    return compiled_pattern


def match(pattern, string, flags=0):
    return compile(pattern, flags).match(string)


def fullmatch(pattern, string, flags=0):
    return compile(pattern, flags).fullmatch(string)


def search(pattern, string, flags=0):
    return compile(pattern, flags).search(string)


def sub(pattern, repl, string, count=0, flags=0):
    return compile(pattern, flags).sub(repl, string, count)


def subn(pattern, repl, string, count=0, flags=0):
    return compile(pattern, flags).subn(repl, string, count)


def split(pattern, string, maxsplit=0, flags=0):
    return compile(pattern, flags).split(string, maxsplit)


def findall(pattern, string, flags=0):
    return compile(pattern, flags).findall(string)


def finditer(pattern, string, flags=0):
    return compile(pattern, flags).finditer(string)


def escape(pattern):
    if isinstance(pattern, str):
        return pattern.translate(special_character_escapes)
    return str(pattern, "latin1").translate(special_character_escapes).encode("latin1")


def purge():
    patterns_in_process.clear()


def _compile_template(pattern, repl):
    from re import _parser

    return _sre.template(pattern, _parser.parse_template(repl, pattern))
