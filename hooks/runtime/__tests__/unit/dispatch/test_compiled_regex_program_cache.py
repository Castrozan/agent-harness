import marshal
import os
import re
import time

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

import compiled_regex_program_cache
from background_daemon_spawner_detectors import (
    KNOWN_DAEMON_OR_SERVICE_SPAWNING_COMMAND_PATTERNS,
)
from compiled_regex_program_cache import CompiledRegexProgramCache


def warmed_cache(cache_path, patterns):
    writer = CompiledRegexProgramCache(cache_path)
    for pattern in patterns:
        writer.compile(pattern, re.IGNORECASE)
    writer.persist()
    return CompiledRegexProgramCache(cache_path)


@pytest.fixture(scope="module")
def cached_and_fresh_rule_programs(tmp_path_factory):
    patterns = KNOWN_DAEMON_OR_SERVICE_SPAWNING_COMMAND_PATTERNS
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


def test_a_run_that_compiles_nothing_new_writes_nothing(tmp_path):
    cache_path = tmp_path / "programs.marshal"
    reader = warmed_cache(cache_path, [r"\bgit\b"])
    written_at = cache_path.stat().st_mtime_ns
    reader.compile(r"\bgit\b", re.IGNORECASE)
    reader.persist()
    assert cache_path.stat().st_mtime_ns == written_at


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


@pytest.mark.parametrize(
    "unusable_cache",
    [
        b"not marshal data",
        marshal.dumps({("a(b)", 0): ("a(b)", 0, [1, 2, 3], 0, {}, (None,))}),
    ],
    ids=["corrupt-file", "undecodable-program"],
)
def test_an_unusable_cache_falls_back_to_compiling(tmp_path, unusable_cache):
    cache_path = tmp_path / "programs.marshal"
    cache_path.write_bytes(unusable_cache)
    cache = CompiledRegexProgramCache(cache_path)
    assert cache.compile("a(b)", 0).match("ab").group(1) == "b"
    assert cache.has_new_programs is True
