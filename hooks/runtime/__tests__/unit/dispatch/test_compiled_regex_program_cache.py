import marshal
import os
import re
import time

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

import compiled_regex_program_cache
from compiled_regex_program_cache import CompiledRegexProgramCache
from prohibited_command_patterns import PROHIBITED_BASH_COMMAND_PATTERNS


def warmed_cache(cache_path, patterns):
    writer = CompiledRegexProgramCache(cache_path)
    for pattern in patterns:
        writer.compile(pattern, re.IGNORECASE)
    writer.persist()
    return CompiledRegexProgramCache(cache_path)


@pytest.fixture(scope="module")
def cached_and_fresh_rule_programs(tmp_path_factory):
    patterns = [rule[0] for rule in PROHIBITED_BASH_COMMAND_PATTERNS]
    reader = warmed_cache(
        tmp_path_factory.mktemp("rules") / "programs.marshal", patterns
    )
    programs = [
        (
            reader.compile(pattern, re.IGNORECASE),
            compiled_regex_program_cache.compile_from_source(pattern, re.IGNORECASE),
        )
        for pattern in patterns
    ]
    assert reader.has_new_programs is False
    return programs


@settings(max_examples=200)
@given(command=st.text())
def test_a_cached_program_matches_exactly_like_a_freshly_compiled_one(
    cached_and_fresh_rule_programs, command
):
    for cached, fresh in cached_and_fresh_rule_programs:
        assert cached.groupindex == fresh.groupindex
        cached_match, fresh_match = cached.search(command), fresh.search(command)
        assert (cached_match and cached_match.regs) == (
            fresh_match and fresh_match.regs
        )


def test_an_undecodable_cached_program_is_recompiled(tmp_path):
    cache_path = tmp_path / "programs.marshal"
    cache_path.write_bytes(
        marshal.dumps({("a(b)", 0): ("a(b)", 0, [1, 2, 3], 0, {}, (None,))})
    )
    cache = CompiledRegexProgramCache(cache_path)
    assert cache.compile("a(b)", 0).match("ab").group(1) == "b"
    assert cache.has_new_programs is True


def test_a_run_that_compiles_nothing_new_writes_nothing(tmp_path):
    cache_path = tmp_path / "programs.marshal"
    reader = warmed_cache(cache_path, [r"\bgit\b"])
    written_at = cache_path.stat().st_mtime_ns
    reader.compile(r"\bgit\b", re.IGNORECASE)
    reader.persist()
    assert cache_path.stat().st_mtime_ns == written_at


def test_a_corrupt_cache_falls_back_to_compiling(tmp_path):
    cache_path = tmp_path / "programs.marshal"
    cache_path.write_bytes(b"not marshal data")
    cache = CompiledRegexProgramCache(cache_path)
    assert cache.compile(r"a(?P<tail>b)", 0).match("ab").group("tail") == "b"


def test_the_cache_stops_growing_at_its_bound(tmp_path, monkeypatch):
    monkeypatch.setattr(compiled_regex_program_cache, "MAXIMUM_CACHED_PROGRAMS", 2)
    cache = CompiledRegexProgramCache(tmp_path / "programs.marshal")
    for literal in ("one", "two", "three"):
        assert cache.compile(literal, 0).search(f"x{literal}")
    assert len(cache.programs) == 2


def test_the_cache_lives_under_the_hook_cache_directory(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path))
    assert compiled_regex_program_cache.regex_program_cache_path().startswith(
        str(tmp_path / "claude-code-hooks" / "regex-programs")
    )


def test_persisting_removes_only_caches_unused_past_retention(tmp_path):
    abandoned = tmp_path / "abandoned.marshal"
    abandoned.write_bytes(b"")
    expired = (
        time.time()
        - compiled_regex_program_cache.SUPERSEDED_CACHE_RETENTION_SECONDS
        - 60
    )
    os.utime(abandoned, (expired, expired))
    still_in_use = tmp_path / "still-in-use.marshal"
    still_in_use.write_bytes(b"")
    warmed_cache(tmp_path / "current.marshal", [r"\bgit\b"])
    assert sorted(entry.name for entry in tmp_path.iterdir()) == [
        "current.marshal",
        "still-in-use.marshal",
    ]
