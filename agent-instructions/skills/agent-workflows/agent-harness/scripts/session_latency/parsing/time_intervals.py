from collections.abc import Iterable
from dataclasses import dataclass


@dataclass(frozen=True, order=True)
class Interval:
    start: float
    end: float


def union_of(intervals: Iterable[Interval]) -> list[Interval]:
    merged: list[Interval] = []
    for interval in sorted(intervals):
        if merged and interval.start <= merged[-1].end:
            merged[-1] = Interval(merged[-1].start, max(merged[-1].end, interval.end))
        else:
            merged.append(interval)
    return merged


def total_length(intervals: Iterable[Interval]) -> float:
    return sum(interval.end - interval.start for interval in intervals)


def subtract(minuend: list[Interval], subtrahend: list[Interval]) -> list[Interval]:
    remainder: list[Interval] = []
    for interval in minuend:
        remainder.extend(uncovered_parts(interval, subtrahend))
    return remainder


def uncovered_parts(interval: Interval, covering: list[Interval]) -> list[Interval]:
    parts: list[Interval] = []
    cursor = interval.start
    for cover in covering:
        if cover.end <= cursor or cover.start >= interval.end:
            continue
        if cover.start > cursor:
            parts.append(Interval(cursor, cover.start))
        cursor = max(cursor, cover.end)
        if cursor >= interval.end:
            break
    if cursor < interval.end:
        parts.append(Interval(cursor, interval.end))
    return parts
