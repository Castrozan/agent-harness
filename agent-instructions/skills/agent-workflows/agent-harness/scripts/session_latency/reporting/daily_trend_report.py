from collections import defaultdict
from collections.abc import Iterator
from datetime import datetime, timedelta

from parsing.session_timeline import SessionTimeline
from parsing.time_intervals import Interval
from reporting.report_formatting import (
    NO_SESSIONS_LINE,
    hours_text,
    markdown_table,
    share_text,
)
from reporting.wall_clock_report import (
    BUCKET_NAMES,
    EMPTY_BUCKETS,
    WallClockBuckets,
    session_activity,
)

DAY_FORMAT = "%Y-%m-%d"
TREND_HEADER = [
    "day",
    "sessions",
    "active",
    "model",
    "tool-blocked",
    "of which subagent waits",
    "harness gap",
]


def daily_trend_table(main_timelines: list[SessionTimeline], earliest_day: str) -> str:
    buckets_by_day = buckets_grouped_by_day(main_timelines, earliest_day)
    if not buckets_by_day:
        return NO_SESSIONS_LINE
    return markdown_table(
        TREND_HEADER,
        [trend_row(day, buckets_by_day[day]) for day in sorted(buckets_by_day)],
    )


def daily_trend_days(
    main_timelines: list[SessionTimeline], earliest_day: str
) -> list[dict[str, object]]:
    buckets_by_day = buckets_grouped_by_day(main_timelines, earliest_day)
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


def buckets_grouped_by_day(
    main_timelines: list[SessionTimeline], earliest_day: str
) -> dict[str, list[WallClockBuckets]]:
    buckets_by_day: dict[str, list[WallClockBuckets]] = defaultdict(list)
    for timeline in main_timelines:
        for day, buckets in session_buckets_by_day(timeline).items():
            if buckets.active and day >= earliest_day:
                buckets_by_day[day].append(buckets)
    return buckets_by_day


def session_buckets_by_day(timeline: SessionTimeline) -> dict[str, WallClockBuckets]:
    activity = session_activity(timeline)
    seconds_by_day: dict[str, dict[str, float]] = defaultdict(
        lambda: dict.fromkeys(BUCKET_NAMES, 0.0)
    )
    for bucket_name in BUCKET_NAMES:
        for interval in getattr(activity, bucket_name):
            for day, seconds in day_slices(interval):
                seconds_by_day[day][bucket_name] += seconds
    return {day: WallClockBuckets(**seconds) for day, seconds in seconds_by_day.items()}


def day_slices(interval: Interval) -> Iterator[tuple[str, float]]:
    cursor = interval.start
    while cursor < interval.end:
        moment = datetime.fromtimestamp(cursor)
        next_midnight = datetime.combine(
            moment.date() + timedelta(days=1), datetime.min.time()
        ).timestamp()
        slice_end = min(interval.end, next_midnight)
        yield moment.strftime(DAY_FORMAT), slice_end - cursor
        cursor = slice_end


def day_of(timestamp: float) -> str:
    return datetime.fromtimestamp(timestamp).strftime(DAY_FORMAT)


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
