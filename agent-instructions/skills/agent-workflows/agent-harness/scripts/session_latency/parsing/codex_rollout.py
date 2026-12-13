import json
import re
from dataclasses import dataclass, field
from typing import Any

from parsing.codex_call_command import resolve_invocation
from parsing.iso_timestamp import epoch_seconds
from parsing.jsonl_rows import JsonRow, read_json_rows
from parsing.session_timeline import (
    CODEX_HARNESS,
    CodexModelItem,
    SessionTimeline,
    ToolCall,
    WallTimeSample,
)

CALL_PAYLOAD_TYPES = ("function_call", "custom_tool_call", "local_shell_call")
OUTPUT_PAYLOAD_TYPES = ("function_call_output", "custom_tool_call_output")
MODEL_ITEM_PAYLOAD_TYPES = ("reasoning", "message")
PROMPT_EVENT_TYPES = ("task_started", "user_message")
NON_MODEL_ROLES = ("user", "developer")
TOOL_CALL_ITEM_KIND = "tool_call"
SKIPPED_LINE_MARKERS = (('"world_state"', 80), ('"additional_tools"', 120))
OUTPUT_EXCERPT_LENGTH = 400
WALL_TIME_PATTERN = re.compile(r"Wall time:? ([0-9.]+) seconds")
FAILURE_PATTERN = re.compile(r'exit_code\\?":\s*[1-9]|Process exited with code [1-9]')


@dataclass(frozen=True)
class PendingCall:
    start: float
    name: str | None
    command: str | None


@dataclass
class RolloutState:
    pending_calls: dict[str | None, PendingCall] = field(default_factory=dict)
    tool_calls: list[ToolCall] = field(default_factory=list)
    model_items: list[CodexModelItem] = field(default_factory=list)
    prompt_times: list[float] = field(default_factory=list)
    wall_time_samples: list[WallTimeSample] = field(default_factory=list)
    previous_event_time: float | None = None
    model: str | None = None


def parse_codex_rollout(path: str) -> SessionTimeline | None:
    state = RolloutState()
    try:
        for row in read_json_rows(path, carries_timeline_data):
            read_row(state, row)
    except OSError:
        return None
    return to_timeline(path, state)


def carries_timeline_data(line: str) -> bool:
    if not line.startswith('{"timestamp"'):
        return False
    return not any(marker in line[:limit] for marker, limit in SKIPPED_LINE_MARKERS)


def read_row(state: RolloutState, row: JsonRow) -> None:
    payload = row.get("payload") or {}
    when = epoch_seconds(row["timestamp"])
    row_type = row.get("type")
    if row_type == "turn_context":
        state.model = payload.get("model")
    elif row_type == "event_msg":
        record_event(state, payload, when)
    elif row_type == "response_item":
        record_response_item(state, payload, when)


def record_event(state: RolloutState, payload: JsonRow, when: float) -> None:
    if payload.get("type") in PROMPT_EVENT_TYPES:
        state.prompt_times.append(when)
        state.previous_event_time = when


def record_response_item(state: RolloutState, payload: JsonRow, when: float) -> None:
    recorder = RESPONSE_ITEM_RECORDERS.get(payload.get("type"))
    if recorder:
        recorder(state, payload, when)


def record_conversation_item(
    state: RolloutState, payload: JsonRow, when: float
) -> None:
    if payload.get("role") not in NON_MODEL_ROLES:
        record_model_item(state, payload.get("type"), when)
    elif payload.get("type") == "message":
        state.previous_event_time = when


def record_model_item(state: RolloutState, kind: str, when: float) -> None:
    if state.previous_event_time is not None:
        state.model_items.append(
            CodexModelItem(
                start=state.previous_event_time,
                end=when,
                kind=kind,
                model=state.model,
            )
        )
    state.previous_event_time = when


def record_call(state: RolloutState, payload: JsonRow, when: float) -> None:
    invocation = resolve_invocation(payload)
    state.pending_calls[payload.get("call_id")] = PendingCall(
        start=when, name=invocation.name, command=invocation.command
    )
    record_model_item(state, TOOL_CALL_ITEM_KIND, when)


def record_output(state: RolloutState, payload: JsonRow, when: float) -> None:
    pending = state.pending_calls.pop(payload.get("call_id"), None)
    state.previous_event_time = when
    if pending is None:
        return
    text = output_text(payload.get("output"))
    state.tool_calls.append(
        ToolCall(
            name=pending.name,
            command=pending.command,
            start=pending.start,
            end=when,
            run_in_background=False,
            permission_source=None,
            is_error=bool(FAILURE_PATTERN.search(text)),
            result_size=len(text),
            input_size=0,
        )
    )
    wall_time = WALL_TIME_PATTERN.search(text[:OUTPUT_EXCERPT_LENGTH])
    if wall_time:
        state.wall_time_samples.append(
            WallTimeSample(
                derived_seconds=when - pending.start,
                reported_seconds=float(wall_time.group(1)),
            )
        )


def output_text(output: Any) -> str:
    if isinstance(output, str):
        return output
    return json.dumps(output)[:OUTPUT_EXCERPT_LENGTH]


RESPONSE_ITEM_RECORDERS = {
    **dict.fromkeys(CALL_PAYLOAD_TYPES, record_call),
    **dict.fromkeys(OUTPUT_PAYLOAD_TYPES, record_output),
    **dict.fromkeys(MODEL_ITEM_PAYLOAD_TYPES, record_conversation_item),
}


def to_timeline(path: str, state: RolloutState) -> SessionTimeline:
    return SessionTimeline(
        harness=CODEX_HARNESS,
        path=path,
        is_sidechain=False,
        model_requests=(),
        codex_model_items=tuple(state.model_items),
        tool_calls=tuple(state.tool_calls),
        prompt_times=tuple(state.prompt_times),
        api_request_starts=(),
        cost=None,
        wall_time_samples=tuple(state.wall_time_samples),
    )
