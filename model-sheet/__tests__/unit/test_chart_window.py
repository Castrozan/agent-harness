from hypothesis import given
from hypothesis import strategies as st

from chart_view import ChartView, closes_window, view_after_key

navigation_keys = st.sampled_from(
    [b"j", b"k", b"h", b"l", b" ", b"\x1b[A", b"\x1b[B", b"\x1b[C", b"\x1b[D"]
)
keys = st.one_of(st.binary(max_size=4), navigation_keys)
CLOSING_INPUTS = (b"q", b"Q", b"\x1b")


@given(
    st.lists(keys, max_size=30),
    st.binary(max_size=4),
    st.integers(1, 5),
    st.integers(0, 8),
)
def test_any_key_sequence_keeps_the_view_in_range_and_only_closing_keys_close(
    key_sequence, probe, layer_count, curve_count
):
    overview = ChartView()
    view = overview

    for key in key_sequence:
        view = view_after_key(view, key, layer_count, curve_count)

    assert 0 <= view.active_layer < layer_count
    assert view.cursor is None or 0 <= view.cursor < curve_count
    assert view.pinned_slots <= frozenset(range(curve_count))
    walked_down_and_up = view_after_key(
        view_after_key(overview, b"j", layer_count, curve_count),
        b"k",
        layer_count,
        curve_count,
    )
    assert walked_down_and_up == overview
    if probe not in CLOSING_INPUTS:
        assert not closes_window(view, probe)
