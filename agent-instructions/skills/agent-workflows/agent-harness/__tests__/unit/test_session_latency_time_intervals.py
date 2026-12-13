from itertools import pairwise

from hypothesis import given, settings
from hypothesis import strategies as strategies
from parsing.time_intervals import Interval, subtract, total_length, union_of


@strategies.composite
def interval_lists(draw):
    pairs = draw(
        strategies.lists(
            strategies.tuples(strategies.integers(0, 40), strategies.integers(1, 10)),
            max_size=8,
        )
    )
    return [Interval(start, start + length) for start, length in pairs]


@settings(max_examples=300, database=None, deadline=None)
@given(interval_lists(), interval_lists())
def test_subtract_keeps_exactly_the_uncovered_time(minuend_parts, subtrahend_parts):
    minuend = union_of(minuend_parts)
    subtrahend = union_of(subtrahend_parts)
    assert all(earlier.end < later.start for earlier, later in pairwise(minuend))

    remainder = subtract(minuend, subtrahend)

    assert remainder == sorted(remainder)
    assert union_of(remainder) == remainder
    assert subtract(remainder, subtrahend) == remainder
    assert total_length(remainder) == total_length(
        union_of(minuend + subtrahend)
    ) - total_length(subtrahend)
