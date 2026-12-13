from collections.abc import Iterable
from dataclasses import dataclass, field

from parsing.session_timeline import ModelRequest

MILLISECONDS_PER_SECOND = 1000
TOOL_USE_BLOCK_KIND = "tool_use"


@dataclass(frozen=True)
class AssistantBlock:
    timestamp: float
    kind: str | None
    thinking_milliseconds: float
    tool_input_stream_milliseconds: float


@dataclass
class RequestBlocks:
    model: str | None
    output_tokens: int = 0
    blocks: list[AssistantBlock] = field(default_factory=list)


class RequestStartMatcher:
    def __init__(self, api_request_starts: list[float]) -> None:
        self._starts = sorted(api_request_starts)
        self._index = 0

    def claim(
        self, first_block_time: float, previous_request_end: float
    ) -> float | None:
        claimed = None
        while self._index < len(self._starts):
            candidate = self._starts[self._index]
            if candidate > first_block_time:
                break
            if claimed is None and candidate >= previous_request_end:
                claimed = candidate
            self._index += 1
        return claimed


def build_model_requests(
    requests: Iterable[RequestBlocks], matcher: RequestStartMatcher
) -> tuple[ModelRequest, ...]:
    model_requests: list[ModelRequest] = []
    previous_end = 0
    for request in requests:
        if not request.blocks:
            continue
        first_block_time = min(block.timestamp for block in request.blocks)
        recorded_start = matcher.claim(first_block_time, previous_end)
        model_request = to_model_request(request, first_block_time, recorded_start)
        model_requests.append(model_request)
        previous_end = model_request.end
    return tuple(model_requests)


def to_model_request(
    request: RequestBlocks, first_block_time: float, recorded_start: float | None
) -> ModelRequest:
    blocks = request.blocks
    first_block = min(blocks, key=lambda block: block.timestamp)
    lead_seconds = first_block_lead_seconds(first_block)
    return ModelRequest(
        start=request_start(recorded_start, first_block_time, lead_seconds),
        end=max(block.timestamp for block in blocks),
        thinking_seconds=thinking_seconds(blocks),
        tool_input_streaming_seconds=tool_input_streaming_seconds(blocks),
        time_to_first_block=time_to_first_block(
            first_block, first_block_time, recorded_start
        ),
        start_recorded=recorded_start is not None,
        output_tokens=request.output_tokens,
        model=request.model,
        tool_use_count=sum(1 for block in blocks if block.kind == TOOL_USE_BLOCK_KIND),
        first_block_time=first_block_time,
    )


def first_block_lead_seconds(first_block: AssistantBlock) -> float:
    return (
        first_block.thinking_milliseconds + first_block.tool_input_stream_milliseconds
    ) / MILLISECONDS_PER_SECOND


def request_start(
    recorded_start: float | None, first_block_time: float, lead_seconds: float
) -> float:
    if recorded_start is None:
        return first_block_time - lead_seconds
    return recorded_start


def time_to_first_block(
    first_block: AssistantBlock, first_block_time: float, recorded_start: float | None
) -> float | None:
    has_lead = bool(
        first_block.thinking_milliseconds or first_block.tool_input_stream_milliseconds
    )
    if recorded_start is None or not has_lead:
        return None
    lead_seconds = first_block_lead_seconds(first_block)
    return max(0, first_block_time - lead_seconds - recorded_start)


def thinking_seconds(blocks: list[AssistantBlock]) -> float:
    return (
        sum(block.thinking_milliseconds for block in blocks) / MILLISECONDS_PER_SECOND
    )


def tool_input_streaming_seconds(blocks: list[AssistantBlock]) -> float:
    return (
        sum(block.tool_input_stream_milliseconds for block in blocks)
        / MILLISECONDS_PER_SECOND
    )
