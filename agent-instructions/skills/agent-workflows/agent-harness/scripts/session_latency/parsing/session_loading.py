import glob
import os
from multiprocessing import Pool
from pathlib import Path

from parsing.claude_transcript import parse_claude_transcript
from parsing.codex_rollout import parse_codex_rollout
from parsing.session_timeline import SessionTimeline

CODEX_PATH_MARKER = "/.codex/"
TRANSCRIPT_PATTERNS = (".claude/projects/**/*.jsonl", ".codex/sessions/**/*.jsonl")
WORKER_COUNT = 8
WORKER_CHUNK_SIZE = 4


def find_transcript_paths(home_directory: Path, modified_after: float) -> list[str]:
    candidates = [
        candidate
        for pattern in TRANSCRIPT_PATTERNS
        for candidate in glob.glob(str(home_directory / pattern), recursive=True)
    ]
    return sorted(
        candidate
        for candidate in candidates
        if os.path.getmtime(candidate) >= modified_after
    )


def parse_transcript(path: str) -> SessionTimeline | None:
    if CODEX_PATH_MARKER in path:
        return parse_codex_rollout(path)
    return parse_claude_transcript(path)


def load_timelines(paths: list[str]) -> list[SessionTimeline]:
    with Pool(WORKER_COUNT) as pool:
        parsed = pool.imap(parse_transcript, paths, chunksize=WORKER_CHUNK_SIZE)
        return [timeline for timeline in parsed if timeline is not None]
