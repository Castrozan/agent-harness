from __future__ import annotations

import json
import threading
from contextlib import contextmanager

from . import claude_turn, rex_block

RESTING_PROGRAM_STATES = frozenset({"idle", "done", "error"})
WORKING_PROGRAM_STATES = frozenset({"working"})
PROGRAM_STATUS_EVENT_KIND = ("block_event", "program_status_changed")
BLOCK_ENDING_EVENT_KINDS = frozenset(
    {("block_closed", None), ("block_event", "child_exited")}
)


def root_program_state(status_records: list[dict]) -> str | None:
    for status_record in status_records:
        if not status_record.get("id"):
            return status_record.get("state")
    return None


def _nested_mapping(mapping, key: str) -> dict:
    value = mapping.get(key) if isinstance(mapping, dict) else None
    return value if isinstance(value, dict) else {}


def _session_event(event_line: str) -> dict:
    try:
        message = json.loads(event_line)
    except json.JSONDecodeError:
        return {}
    return _nested_mapping(_nested_mapping(message, "payload"), "event")


def _root_program_reaches(status_change: dict, awaited_states: frozenset[str]) -> bool:
    if status_change.get("id"):
        return False
    status_record = _nested_mapping(status_change, "record")
    return status_record.get("state") in awaited_states


def _state_verdict(
    event_line: str, block_identifier: str, awaited_states: frozenset[str]
) -> bool | None:
    event = _session_event(event_line)
    event_payload = _nested_mapping(event, "payload")
    if event_payload.get("block_id") != block_identifier:
        return None
    event_kind = (event.get("type"), event_payload.get("name"))
    if event_kind in BLOCK_ENDING_EVENT_KINDS:
        return False
    status_change = _nested_mapping(event_payload, "payload")
    if event_kind == PROGRAM_STATUS_EVENT_KIND and _root_program_reaches(
        status_change, awaited_states
    ):
        return True
    return None


def _state_verdict_from_stream(
    event_lines, block_identifier: str, awaited_states: frozenset[str]
) -> bool:
    for event_line in event_lines:
        verdict = _state_verdict(event_line, block_identifier, awaited_states)
        if verdict is not None:
            return verdict
    return False


@contextmanager
def _session_events_within(block_identifier: str, deadline_seconds: float):
    event_stream = rex_block.follow_session_events(block_identifier)
    deadline = threading.Timer(deadline_seconds, event_stream.terminate)
    deadline.daemon = True
    deadline.start()
    try:
        yield event_stream.stdout
    finally:
        deadline.cancel()
        event_stream.terminate()
        event_stream.wait()


def _claude_process_in(block_identifier: str) -> int | None:
    return claude_turn.process_of_claude(
        rex_block.program_status_records(block_identifier)
    )


def wait_until_program_rests(block_identifier: str, deadline_seconds: float) -> bool:
    claude_process = _claude_process_in(block_identifier)
    if claude_process:
        return claude_turn.wait_until_turn_is(
            over=True,
            process_identifier=claude_process,
            deadline_seconds=deadline_seconds,
        )
    with _session_events_within(block_identifier, deadline_seconds) as event_lines:
        current_state = root_program_state(
            rex_block.program_status_records(block_identifier)
        )
        if current_state in RESTING_PROGRAM_STATES:
            return True
        return _state_verdict_from_stream(
            event_lines, block_identifier, RESTING_PROGRAM_STATES
        )


def submit_text_and_wait_until_program_works(
    block_identifier: str, text: str, deadline_seconds: float
) -> bool:
    claude_process = _claude_process_in(block_identifier)
    if claude_process:
        rex_block.submit_text(block_identifier, text)
        return claude_turn.wait_until_turn_is(
            over=False,
            process_identifier=claude_process,
            deadline_seconds=deadline_seconds,
        )
    with _session_events_within(block_identifier, deadline_seconds) as event_lines:
        rex_block.submit_text(block_identifier, text)
        return _state_verdict_from_stream(
            event_lines, block_identifier, WORKING_PROGRAM_STATES
        )
