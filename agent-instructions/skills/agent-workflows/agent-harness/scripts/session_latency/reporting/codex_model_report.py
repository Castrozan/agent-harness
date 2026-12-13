from collections import defaultdict

from parsing.session_timeline import SessionTimeline, WallTimeSample
from reporting.report_formatting import (
    DURATION_STATISTICS_HEADER,
    NO_SESSIONS_LINE,
    SECONDS_PER_HOUR,
    markdown_table,
    percentile,
    statistics_row,
)


def codex_model_report(timelines: list[SessionTimeline]) -> list[str]:
    return [model_item_table(timelines), *wall_time_validation(timelines)]


def durations_by_kind(
    timelines: list[SessionTimeline],
) -> dict[str | None, list[float]]:
    durations: dict[str | None, list[float]] = defaultdict(list)
    for timeline in timelines:
        for item in timeline.codex_model_items:
            durations[item.kind].append(item.duration)
    return durations


def model_item_table(timelines: list[SessionTimeline]) -> str:
    by_kind = durations_by_kind(timelines)
    whole = sum(sum(durations) for durations in by_kind.values())
    if not whole:
        return NO_SESSIONS_LINE
    rows = [
        statistics_row(kind, durations, whole) for kind, durations in by_kind.items()
    ]
    return markdown_table(
        ["model item (gap since previous event)", "n", *DURATION_STATISTICS_HEADER[1:]],
        rows,
    )


def wall_time_validation(timelines: list[SessionTimeline]) -> list[str]:
    samples = [
        sample for timeline in timelines for sample in timeline.wall_time_samples
    ]
    if not samples:
        return []
    return [validation_text(samples)]


def validation_text(samples: list[WallTimeSample]) -> str:
    differences = [
        sample.derived_seconds - sample.reported_seconds for sample in samples
    ]
    derived = sum(sample.derived_seconds for sample in samples)
    reported = sum(sample.reported_seconds for sample in samples)
    return (
        f"\nvalidation vs Codex-reported wall time: {len(samples)} calls, "
        "timestamp-derived minus reported: "
        f"p50={percentile(differences, 0.5):.2f}s "
        f"p90={percentile(differences, 0.9):.2f}s; "
        f"sum derived={derived / SECONDS_PER_HOUR:.2f}h "
        f"reported={reported / SECONDS_PER_HOUR:.2f}h"
    )
