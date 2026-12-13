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
    lead_seconds = (
        first_block.thinking_milliseconds + first_block.tool_input_stream_milliseconds
    ) / MILLISECONDS_PER_SECOND
    start_recorded = recorded_start is not None
    start = recorded_start if start_recorded else first_block_time - lead_seconds
    has_lead = bool(
        first_block.thinking_milliseconds or first_block.tool_input_stream_milliseconds
    )
    time_to_first_block = None
    if start_recorded and has_lead:
        time_to_first_block = max(0, first_block_time - lead_seconds - start)
    return ModelRequest(
        start=start,
        end=max(block.timestamp for block in blocks),
        thinking_seconds=sum(block.thinking_milliseconds for block in blocks)
        / MILLISECONDS_PER_SECOND,
        tool_input_streaming_seconds=sum(
            block.tool_input_stream_milliseconds for block in blocks
        )
        / MILLISECONDS_PER_SECOND,
        time_to_first_block=time_to_first_block,
        start_recorded=start_recorded,
        output_tokens=request.output_tokens,
        model=request.model,
        tool_use_count=sum(1 for block in blocks if block.kind == TOOL_USE_BLOCK_KIND),
        first_block_time=first_block_time,
    )
