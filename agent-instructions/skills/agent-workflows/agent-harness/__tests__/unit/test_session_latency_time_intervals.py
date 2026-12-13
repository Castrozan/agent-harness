import random

import pytest
from parsing.time_intervals import Interval, subtract, total_length, union_of


def intervals_from(pairs):
    return [Interval(start, end) for start, end in pairs]


def test_union_merges_overlapping_and_touching_intervals():
    merged = union_of(intervals_from([(5, 8), (0, 2), (2, 4), (3, 3.5), (10, 11)]))

    assert merged == intervals_from([(0, 4), (5, 8), (10, 11)])


def test_subtract_removes_covered_parts():
    remainder = subtract(
        intervals_from([(0, 10)]), intervals_from([(2, 3), (5, 6), (9, 12)])
    )

    assert remainder == intervals_from([(0, 2), (3, 5), (6, 9)])


def test_subtract_drops_fully_covered_interval():
    assert subtract(intervals_from([(2, 3)]), intervals_from([(0, 10)])) == []


def random_intervals(generator: random.Random):
    pairs = []
    for _ in range(generator.randint(0, 8)):
        start = generator.randint(0, 40)
        pairs.append((start, start + generator.randint(1, 10)))
    return intervals_from(pairs)


@pytest.mark.parametrize("seed", range(200))
def test_interval_algebra_invariants(seed):
    generator = random.Random(seed)
    minuend = union_of(random_intervals(generator))
    subtrahend = union_of(random_intervals(generator))

    remainder = subtract(minuend, subtrahend)

    assert remainder == sorted(remainder)
    assert union_of(remainder) == remainder
    assert subtract(remainder, subtrahend) == remainder
    assert total_length(remainder) == total_length(
        union_of(minuend + subtrahend)
    ) - total_length(subtrahend)
