from collections import defaultdict
from dataclasses import dataclass

from parsing.session_timeline import ModelRequest, SessionTimeline
from reporting.report_formatting import (
    NO_SESSIONS_LINE,
    SECONDS_PER_HOUR,
    hours_text,
    markdown_table,
    percentile,
    share_text,
)

MODEL_TABLE_LIMIT = 6
MINIMUM_RECORDED_API_SECONDS = 5
MILLISECONDS_PER_SECOND = 1000


@dataclass(frozen=True)
class ApiDurationComparison:
    derived_seconds: float
    recorded_seconds: float


def claude_model_report(
    timelines: list[SessionTimeline], main_timelines: list[SessionTimeline]
) -> list[str]:
    requests = all_model_requests(timelines)
    known = [request for request in requests if request.start_recorded]
    heading = (
        f"\nmodel requests: {len(requests)} "
        f"({len(known)} with recorded request start)\n"
    )
    whole = total_duration(known)
    if not whole:
        return [heading, NO_SESSIONS_LINE]
    return [
        heading,
        phase_table(known, whole),
        "",
        model_table(known),
        *api_duration_validation(main_timelines),
    ]


def all_model_requests(timelines: list[SessionTimeline]) -> list[ModelRequest]:
    return [request for timeline in timelines for request in timeline.model_requests]


def total_duration(requests: list[ModelRequest]) -> float:
    return sum(request.duration for request in requests)


def percentile_cells(samples: list[float]) -> list[str]:
    return [f"{percentile(samples, 0.5):.2f}", f"{percentile(samples, 0.9):.1f}"]


def phase_table(known: list[ModelRequest], whole: float) -> str:
    first_block_waits = [request.time_to_first_block for request in known]
    first_block_total = total_wait(first_block_waits)
    thinking = [request.thinking_seconds for request in known]
    tool_input = [request.tool_input_streaming_seconds for request in known]
    unattributed = whole - sum(thinking) - sum(tool_input) - first_block_total
    rows = [
        first_block_row(first_block_waits, first_block_total, whole),
        phase_row("thinking", thinking, whole),
        phase_row("streaming tool inputs", tool_input, whole),
        unattributed_row(unattributed, whole),
        whole_row(known, whole),
    ]
    return markdown_table(["model phase", "time", "share", "p50 s", "p90 s"], rows)


def total_wait(waits: list[float | None]) -> float:
    return sum(wait or 0 for wait in waits)


def first_block_row(waits: list[float | None], total: float, whole: float) -> list[str]:
    recorded_waits = [wait for wait in waits if wait is not None]
    return [
        "wait for first block (TTFB, queue, prompt processing)",
        hours_text(total),
        share_text(total, whole),
        *percentile_cells(recorded_waits),
    ]


def phase_row(label: str, seconds_per_request: list[float], whole: float) -> list[str]:
    total = sum(seconds_per_request)
    return [
        label,
        hours_text(total),
        share_text(total, whole),
        *percentile_cells([seconds for seconds in seconds_per_request if seconds]),
    ]


def unattributed_row(unattributed: float, whole: float) -> list[str]:
    return [
        "text output and unattributed",
        hours_text(unattributed),
        share_text(unattributed, whole),
        "",
        "",
    ]


def whole_row(known: list[ModelRequest], whole: float) -> list[str]:
    durations = [request.duration for request in known]
    return ["whole request", hours_text(whole), "100%", *percentile_cells(durations)]


def model_table(known: list[ModelRequest]) -> str:
    requests_by_model: dict[str | None, list[ModelRequest]] = defaultdict(list)
    for request in known:
        requests_by_model[request.model].append(request)
    most_used = sorted(requests_by_model.items(), key=lambda item: -len(item[1]))
    rows = [
        model_row(model, requests) for model, requests in most_used[:MODEL_TABLE_LIMIT]
    ]
    return markdown_table(
        ["model", "requests", "p50 s", "p90 s", "TTFB p50 s", "output tok/s"], rows
    )


def model_row(model: str | None, requests: list[ModelRequest]) -> list[object]:
    durations = [request.duration for request in requests]
    output_tokens = sum(request.output_tokens for request in requests)
    return [
        model,
        len(requests),
        f"{percentile(durations, 0.5):.1f}",
        f"{percentile(durations, 0.9):.1f}",
        f"{percentile(recorded_waits(requests), 0.5):.2f}",
        f"{output_tokens / max(1, streaming_seconds(requests)):.0f}",
    ]


def recorded_waits(requests: list[ModelRequest]) -> list[float]:
    waits = [request.time_to_first_block for request in requests]
    return [wait for wait in waits if wait is not None]


def streaming_seconds(requests: list[ModelRequest]) -> float:
    return sum(
        request.duration - (request.time_to_first_block or 0) for request in requests
    )


def api_duration_validation(main_timelines: list[SessionTimeline]) -> list[str]:
    comparisons = [
        api_duration_comparison(timeline)
        for timeline in main_timelines
        if has_recorded_api_duration(timeline)
    ]
    if not comparisons:
        return []
    return [validation_text(comparisons)]


def has_recorded_api_duration(timeline: SessionTimeline) -> bool:
    return bool(
        timeline.cost
        and timeline.cost.total_api_duration_milliseconds
        and timeline.api_request_starts
    )


def api_duration_comparison(timeline: SessionTimeline) -> ApiDurationComparison:
    recorded_milliseconds = timeline.cost.total_api_duration_milliseconds
    return ApiDurationComparison(
        derived_seconds=total_duration(list(timeline.model_requests)),
        recorded_seconds=recorded_milliseconds / MILLISECONDS_PER_SECOND,
    )


def validation_text(comparisons: list[ApiDurationComparison]) -> str:
    ratios = [
        comparison.derived_seconds / comparison.recorded_seconds
        for comparison in comparisons
        if comparison.recorded_seconds > MINIMUM_RECORDED_API_SECONDS
    ]
    derived = sum(comparison.derived_seconds for comparison in comparisons)
    recorded = sum(comparison.recorded_seconds for comparison in comparisons)
    return (
        "\nvalidation vs harness-recorded totalAPIDuration: "
        f"{len(ratios)} sessions, ratio derived/recorded "
        f"p25={percentile(ratios, 0.25):.2f} p50={percentile(ratios, 0.5):.2f} "
        f"p75={percentile(ratios, 0.75):.2f}; "
        f"sum derived={derived / SECONDS_PER_HOUR:.1f}h "
        f"recorded={recorded / SECONDS_PER_HOUR:.1f}h"
    )
