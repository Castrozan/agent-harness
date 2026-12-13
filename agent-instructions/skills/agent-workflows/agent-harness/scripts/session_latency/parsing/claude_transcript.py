import json

from parsing.claude_assistant_rows import record_assistant_row
from parsing.claude_model_requests import RequestStartMatcher, build_model_requests
from parsing.claude_transcript_state import TranscriptState
from parsing.iso_timestamp import epoch_seconds
from parsing.jsonl_rows import JsonRow, read_json_rows
from parsing.session_timeline import (
    CLAUDE_HARNESS,
    CostState,
    SessionTimeline,
    ToolCall,
)

SUBAGENT_PATH_MARKER = "/subagents/"
COST_STATE_ROW_TYPE = "cost-state"
API_REQUEST_ROW_TYPE = "api-request"
ASSISTANT_ROW_TYPE = "assistant"
USER_ROW_TYPE = "user"
TOOL_RESULT_BLOCK_KIND = "tool_result"


def parse_claude_transcript(path: str) -> SessionTimeline | None:
    state = TranscriptState(is_sidechain=SUBAGENT_PATH_MARKER in path)
    try:
        for row in read_json_rows(path, carries_timeline_data):
            read_row(state, row)
    except OSError:
        return None
    return to_timeline(path, state)


def carries_timeline_data(line: str) -> bool:
    return '"timestamp"' in line or f'"{COST_STATE_ROW_TYPE}"' in line


def read_row(state: TranscriptState, row: JsonRow) -> None:
    row_type = row.get("type")
    if row_type == COST_STATE_ROW_TYPE:
        state.cost_row = row
        return
    when = admitted_row_time(state, row)
    recorder = ROW_RECORDERS.get(row_type)
    if when is not None and recorder:
        recorder(state, row, when)


def admitted_row_time(state: TranscriptState, row: JsonRow) -> float | None:
    timestamp = row.get("timestamp")
    if not timestamp or is_repeated_row(state, row):
        return None
    when = epoch_seconds(timestamp)
    if row.get("isSidechain"):
        state.is_sidechain = True
    return when


def record_api_request_row(state: TranscriptState, row: JsonRow, when: float) -> None:
    state.api_request_starts.append(when)


def is_repeated_row(state: TranscriptState, row: JsonRow) -> bool:
    row_identifier = row.get("uuid")
    if not row_identifier:
        return False
    if row_identifier in state.seen_uuids:
        return True
    state.seen_uuids.add(row_identifier)
    return False


def record_user_row(state: TranscriptState, row: JsonRow, when: float) -> None:
    resolutions = [
        resolve_tool_result(state, row, block, when)
        for block in message_content_blocks(row)
    ]
    if any(resolutions) or is_not_a_prompt(row):
        return
    state.prompt_times.append(when)


def message_content_blocks(row: JsonRow) -> list[JsonRow]:
    content = (row.get("message") or {}).get("content")
    return content if isinstance(content, list) else []


def is_not_a_prompt(row: JsonRow) -> bool:
    return bool(
        row.get("isMeta") or not row.get("promptId") or row.get("sourceToolUseID")
    )


def resolve_tool_result(
    state: TranscriptState, row: JsonRow, block: JsonRow, when: float
) -> bool:
    if block.get("type") != TOOL_RESULT_BLOCK_KIND:
        return False
    pending = state.pending_tool_calls.pop(block.get("tool_use_id"), None)
    if pending is None:
        return False
    state.finished_tool_calls.append(
        ToolCall(
            name=pending.name,
            command=pending.command,
            start=pending.start,
            end=when,
            run_in_background=pending.run_in_background,
            permission_source=(row.get("permissionDecision") or {}).get("source"),
            is_error=bool(block.get("is_error")),
            result_size=len(json.dumps(block.get("content"))),
            input_size=pending.input_size,
        )
    )
    return True


ROW_RECORDERS = {
    API_REQUEST_ROW_TYPE: record_api_request_row,
    ASSISTANT_ROW_TYPE: record_assistant_row,
    USER_ROW_TYPE: record_user_row,
}


def to_timeline(path: str, state: TranscriptState) -> SessionTimeline:
    matcher = RequestStartMatcher(state.api_request_starts)
    return SessionTimeline(
        harness=CLAUDE_HARNESS,
        path=path,
        is_sidechain=state.is_sidechain,
        model_requests=build_model_requests(state.requests.values(), matcher),
        codex_model_items=(),
        tool_calls=tuple(state.finished_tool_calls),
        prompt_times=tuple(state.prompt_times),
        api_request_starts=tuple(sorted(state.api_request_starts)),
        cost=cost_state(state.cost_row),
        wall_time_samples=(),
    )


def cost_state(cost_row: JsonRow | None) -> CostState | None:
    if not cost_row:
        return None
    return CostState(
        total_api_duration_milliseconds=cost_row.get("totalAPIDuration"),
        total_tool_duration_milliseconds=cost_row.get("totalToolDuration"),
        total_duration_milliseconds=cost_row.get("totalDuration"),
    )
