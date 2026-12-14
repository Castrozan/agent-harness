import argparse
import json
import sys
import time
from collections.abc import Sequence
from dataclasses import asdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from parsing.session_loading import find_transcript_paths, load_timelines  # noqa: E402
from parsing.session_timeline import SessionTimeline  # noqa: E402
from reporting.daily_trend_report import day_of  # noqa: E402
from reporting.latency_report import (  # noqa: E402
    build_daily_trend,
    build_daily_trend_harnesses,
    build_report,
)

SECONDS_PER_DAY = 86400
DEFAULT_DAYS = 14


def parse_arguments(argument_list: Sequence[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Report where Claude Code and Codex session time goes."
    )
    parser.add_argument(
        "--days",
        type=float,
        default=DEFAULT_DAYS,
        help="include transcripts modified within this many days",
    )
    parser.add_argument(
        "--parsed-output",
        type=Path,
        default=None,
        help="write the parsed session timelines as JSON to this path",
    )
    parser.add_argument(
        "--trend",
        action="store_true",
        help="print only the per-day share of active time, one row per day",
    )
    parser.add_argument(
        "--snapshot",
        action="store_true",
        help="print the per-day seconds of each harness as JSON",
    )
    return parser.parse_args(argument_list)


def trend_snapshot(
    window_days: float, timelines: list[SessionTimeline], earliest_day: str
) -> str:
    return json.dumps(
        {
            "windowDays": window_days,
            "harnesses": build_daily_trend_harnesses(timelines, earliest_day),
        }
    )


def write_parsed_timelines(path: Path, timelines: list[SessionTimeline]) -> None:
    with path.open("w", encoding="utf-8") as handle:
        json.dump([asdict(timeline) for timeline in timelines], handle)


def main(argument_list: Sequence[str]) -> int:
    arguments = parse_arguments(argument_list)
    modified_after = time.time() - arguments.days * SECONDS_PER_DAY
    paths = find_transcript_paths(Path.home(), modified_after)
    print(
        f"files: {len(paths)} modified in last {arguments.days:g} days",
        file=sys.stderr,
    )
    timelines = load_timelines(paths)
    earliest_day = day_of(modified_after)
    if arguments.parsed_output is not None:
        write_parsed_timelines(arguments.parsed_output, timelines)
    if arguments.snapshot:
        print(trend_snapshot(arguments.days, timelines, earliest_day))
        return 0
    if arguments.trend:
        print(build_daily_trend(timelines, earliest_day))
        return 0
    print(build_report(timelines))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
