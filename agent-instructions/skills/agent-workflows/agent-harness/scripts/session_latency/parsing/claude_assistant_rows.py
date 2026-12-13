import json

from parsing.claude_model_requests import AssistantBlock, RequestBlocks
from parsing.claude_transcript_state import PendingToolCall, TranscriptState
from parsing.jsonl_rows import JsonRow

TOOL_USE_BLOCK_KIND = "tool_use"
BASH_TOOL_NAME = "Bash"


def record_assistant_row(state: TranscriptState, row: JsonRow, when: float) -> None:
    message = row.get("message") or {}
    content = message.get("content") or []
    request = request_for_message(state, row, message)
    request.output_tokens = latest_output_tokens(message, request.output_tokens)
    request.blocks.extend(assistant_blocks(content, row, when))
    record_tool_uses(state, content, when)


def request_for_message(
    state: TranscriptState, row: JsonRow, message: JsonRow
) -> RequestBlocks:
    request_identifier = row.get("requestId") or message.get("id")
    return state.requests.setdefault(
        request_identifier, RequestBlocks(model=message.get("model"))
    )


def latest_output_tokens(message: JsonRow, previous_output_tokens: int) -> int:
    reported = (message.get("usage") or {}).get("output_tokens")
    return reported or previous_output_tokens


def assistant_blocks(
    content: list[JsonRow], row: JsonRow, when: float
) -> list[AssistantBlock]:
    return [
        assistant_block(block, row, when, block_index == 0)
        for block_index, block in enumerate(content)
    ]


def assistant_block(
    block: JsonRow, row: JsonRow, when: float, carries_row_durations: bool
) -> AssistantBlock:
    return AssistantBlock(
        timestamp=when,
        kind=block.get("type"),
        thinking_milliseconds=row_duration(
            row, "thinkingDurationMs", carries_row_durations
        ),
        tool_input_stream_milliseconds=row_duration(
            row, "toolInputStreamMs", carries_row_durations
        ),
    )


def row_duration(row: JsonRow, key: str, carries_row_durations: bool) -> float:
    if not carries_row_durations:
        return 0
    return row.get(key) or 0


def record_tool_uses(
    state: TranscriptState, content: list[JsonRow], when: float
) -> None:
    for block in content:
        if block.get("type") == TOOL_USE_BLOCK_KIND:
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
