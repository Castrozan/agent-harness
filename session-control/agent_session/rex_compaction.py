from __future__ import annotations

from . import rex_block
from .rex_program_rest import (
    submit_text_and_wait_until_program_works,
    wait_until_program_rests,
)

COMPACT_COMMAND = "/compact"
CONTINUATION_PROMPT = "Compaction ended. Continue from where you left off."
PROGRAM_REST_DEADLINE_SECONDS = 3600
COMPACTION_START_DEADLINE_SECONDS = 10


def compact_when_resting_then_continue(block_identifier: str) -> None:
    if not wait_until_program_rests(block_identifier, PROGRAM_REST_DEADLINE_SECONDS):
        return
    submit_text_and_wait_until_program_works(
        block_identifier, COMPACT_COMMAND, COMPACTION_START_DEADLINE_SECONDS
    )
    if wait_until_program_rests(block_identifier, PROGRAM_REST_DEADLINE_SECONDS):
        rex_block.submit_text_as_paste(block_identifier, CONTINUATION_PROMPT)
