import os
import re
import time

import pytest

import compiled_regex_program_cache
from compiled_regex_program_cache import CompiledRegexProgramCache
from prohibited_command_patterns import PROHIBITED_BASH_COMMAND_PATTERNS

SAMPLE_COMMANDS = [
    "git status --short | head",
    "git add -A",
    "nix flake check",
    "date -u +%H",
    "cd x && python3 -m pytest __tests__/unit/ ; ls -la",
    "herdr pane close",
    "ls -la /tmp",
]


def warmed_cache(cache_path, patterns):
    writer = CompiledRegexProgramCache(cache_path)
    for pattern in patterns:
        writer.compile(pattern, re.IGNORECASE)
    writer.persist()
    return CompiledRegexProgramCache(cache_path)


@pytest.mark.parametrize("rule", PROHIBITED_BASH_COMMAND_PATTERNS)
def test_a_cached_program_matches_exactly_like_a_freshly_compiled_one(rule, tmp_path):
    pattern = rule[0]
    reader = warmed_cache(tmp_path / "programs.pickle", [pattern])
    cached = reader.compile(pattern, re.IGNORECASE)
    fresh = compiled_regex_program_cache.compile_from_source(pattern, re.IGNORECASE)
    assert reader.has_new_programs is False
    assert cached.groupindex == fresh.groupindex
    for command in SAMPLE_COMMANDS:
        cached_match, fresh_match = cached.search(command), fresh.search(command)
        assert (cached_match and cached_match.span()) == (
            fresh_match and fresh_match.span()
        )


def test_a_run_that_compiles_nothing_new_writes_nothing(tmp_path):
    cache_path = tmp_path / "programs.pickle"
    reader = warmed_cache(cache_path, [r"\bgit\b"])
    written_at = cache_path.stat().st_mtime_ns
    reader.compile(r"\bgit\b", re.IGNORECASE)
    reader.persist()
    assert cache_path.stat().st_mtime_ns == written_at


def test_a_corrupt_cache_falls_back_to_compiling(tmp_path):
    cache_path = tmp_path / "programs.pickle"
    cache_path.write_bytes(b"not a pickle")
    cache = CompiledRegexProgramCache(cache_path)
    assert cache.compile(r"a(?P<tail>b)", 0).match("ab").group("tail") == "b"


def test_the_cache_stops_growing_at_its_bound(tmp_path, monkeypatch):
    monkeypatch.setattr(compiled_regex_program_cache, "MAXIMUM_CACHED_PROGRAMS", 2)
    cache = CompiledRegexProgramCache(tmp_path / "programs.pickle")
    for literal in ("one", "two", "three"):
        assert cache.compile(literal, 0).search(f"x{literal}")
    assert len(cache.programs) == 2


def test_the_cache_lives_under_the_hook_cache_directory(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path))
    assert compiled_regex_program_cache.regex_program_cache_path().startswith(
        str(tmp_path / "claude-code-hooks" / "regex-programs")
    )


def test_persisting_removes_only_caches_unused_past_retention(tmp_path):
    abandoned = tmp_path / "abandoned.pickle"
    abandoned.write_bytes(b"")
    expired = (
        time.time()
        - compiled_regex_program_cache.SUPERSEDED_CACHE_RETENTION_SECONDS
        - 60
    )
    os.utime(abandoned, (expired, expired))
    still_in_use = tmp_path / "still-in-use.pickle"
    still_in_use.write_bytes(b"")
    warmed_cache(tmp_path / "current.pickle", [r"\bgit\b"])
    assert sorted(entry.name for entry in tmp_path.iterdir()) == [
        "current.pickle",
        "still-in-use.pickle",
    ]
