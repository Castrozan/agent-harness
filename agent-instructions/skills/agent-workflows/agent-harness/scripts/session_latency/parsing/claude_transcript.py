import json
from dataclasses import dataclass, field

from parsing.claude_model_requests import (
    AssistantBlock,
    RequestBlocks,
    RequestStartMatcher,
    build_model_requests,
)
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
TOOL_USE_BLOCK_KIND = "tool_use"
TOOL_RESULT_BLOCK_KIND = "tool_result"
BASH_TOOL_NAME = "Bash"


@dataclass(frozen=True)
class PendingToolCall:
    start: float
    name: str | None
    command: str | None
    run_in_background: bool
    input_size: int


@dataclass
class TranscriptState:
    is_sidechain: bool
    pending_tool_calls: dict[str, PendingToolCall] = field(default_factory=dict)
    finished_tool_calls: list[ToolCall] = field(default_factory=list)
    requests: dict[str | None, RequestBlocks] = field(default_factory=dict)
    api_request_starts: list[float] = field(default_factory=list)
    prompt_times: list[float] = field(default_factory=list)
    seen_uuids: set[str] = field(default_factory=set)
    cost_row: JsonRow | None = None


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
    timestamp = row.get("timestamp")
    if not timestamp or is_repeated_row(state, row):
        return
    when = epoch_seconds(timestamp)
    if row.get("isSidechain"):
        state.is_sidechain = True
    if row_type == API_REQUEST_ROW_TYPE:
        state.api_request_starts.append(when)
    elif row_type == ASSISTANT_ROW_TYPE:
        record_assistant_row(state, row, when)
    elif row_type == USER_ROW_TYPE:
        record_user_row(state, row, when)


def is_repeated_row(state: TranscriptState, row: JsonRow) -> bool:
    row_identifier = row.get("uuid")
    if not row_identifier:
        return False
    if row_identifier in state.seen_uuids:
        return True
    state.seen_uuids.add(row_identifier)
    return False


def record_assistant_row(state: TranscriptState, row: JsonRow, when: float) -> None:
    message = row.get("message") or {}
    request_identifier = row.get("requestId") or message.get("id")
    request = state.requests.setdefault(
        request_identifier, RequestBlocks(model=message.get("model"))
    )
    request.output_tokens = (message.get("usage") or {}).get(
        "output_tokens"
    ) or request.output_tokens
    for block_index, block in enumerate(message.get("content") or []):
        kind = block.get("type")
        carries_row_durations = block_index == 0
        request.blocks.append(
            AssistantBlock(
                timestamp=when,
                kind=kind,
                thinking_milliseconds=(
                    row.get("thinkingDurationMs") or 0 if carries_row_durations else 0
                ),
                tool_input_stream_milliseconds=(
                    row.get("toolInputStreamMs") or 0 if carries_row_durations else 0
                ),
            )
        )
        if kind == TOOL_USE_BLOCK_KIND:
            state.pending_tool_calls[block["id"]] = pending_tool_call(block, when)


def pending_tool_call(block: JsonRow, when: float) -> PendingToolCall:
    tool_input = block.get("input") or {}
    name = block.get("name")
    return PendingToolCall(
        start=when,
        name=name,
        command=tool_input.get("command") if name == BASH_TOOL_NAME else None,
        run_in_background=bool(tool_input.get("run_in_background")),
        input_size=len(json.dumps(tool_input)),
    )


def record_user_row(state: TranscriptState, row: JsonRow, when: float) -> None:
    content = (row.get("message") or {}).get("content")
    resolved_any_tool_call = False
    if isinstance(content, list):
        for block in content:
            if resolve_tool_result(state, row, block, when):
                resolved_any_tool_call = True
    if resolved_any_tool_call:
        return
    if row.get("isMeta") or not row.get("promptId") or row.get("sourceToolUseID"):
        return
    state.prompt_times.append(when)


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
