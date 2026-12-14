from collections import defaultdict
from datetime import datetime

from parsing.session_timeline import SessionTimeline
from reporting.report_formatting import (
    NO_SESSIONS_LINE,
    hours_text,
    markdown_table,
    share_text,
)
from reporting.wall_clock_report import (
    EMPTY_BUCKETS,
    WallClockBuckets,
    foreground_tool_intervals,
    model_intervals,
    session_buckets,
)

TREND_HEADER = [
    "day",
    "sessions",
    "active",
    "model",
    "tool-blocked",
    "of which subagent waits",
    "harness gap",
]


def daily_trend_table(main_timelines: list[SessionTimeline]) -> str:
    buckets_by_day = buckets_grouped_by_start_day(main_timelines)
    if not buckets_by_day:
        return NO_SESSIONS_LINE
    return markdown_table(
        TREND_HEADER,
        [trend_row(day, buckets_by_day[day]) for day in sorted(buckets_by_day)],
    )


def daily_trend_days(main_timelines: list[SessionTimeline]) -> list[dict[str, object]]:
    buckets_by_day = buckets_grouped_by_start_day(main_timelines)
    return [day_totals(day, buckets_by_day[day]) for day in sorted(buckets_by_day)]


def day_totals(
    day: str, session_buckets_list: list[WallClockBuckets]
) -> dict[str, object]:
    total = sum(session_buckets_list, EMPTY_BUCKETS)
    return {
        "day": day,
        "sessionCount": len(session_buckets_list),
        "activeSeconds": round(total.active, 1),
        "modelSeconds": round(total.model, 1),
        "toolBlockedSeconds": round(total.tool, 1),
        "delegationSeconds": round(total.delegation, 1),
        "harnessGapSeconds": round(total.harness_gap, 1),
    }


def buckets_grouped_by_start_day(
    main_timelines: list[SessionTimeline],
) -> dict[str, list[WallClockBuckets]]:
    buckets_by_day: dict[str, list[WallClockBuckets]] = defaultdict(list)
    for timeline in main_timelines:
        buckets = session_buckets(timeline)
        if buckets.active:
            buckets_by_day[start_day(timeline)].append(buckets)
    return buckets_by_day


def start_day(timeline: SessionTimeline) -> str:
    first_activity = min(
        interval.start
        for interval in (
            *model_intervals(timeline),
            *foreground_tool_intervals(timeline),
        )
    )
    return datetime.fromtimestamp(first_activity).strftime("%Y-%m-%d")


def trend_row(day: str, session_buckets_list: list[WallClockBuckets]) -> list[object]:
    total = sum(session_buckets_list, EMPTY_BUCKETS)
    return [
        day,
        len(session_buckets_list),
        hours_text(total.active),
        share_text(total.model, total.active),
        share_text(total.tool, total.active),
        share_text(total.delegation, total.active),
        share_text(total.harness_gap, total.active),
    ]
