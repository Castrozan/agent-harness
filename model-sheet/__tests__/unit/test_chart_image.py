from defusedxml import ElementTree
from hypothesis import given
from hypothesis import strategies as st

from chart_data import ChartLayer
from chart_image import chart_svg
from chart_view import ChartView
from effort_curves import EffortCurve, EffortPoint

points = st.builds(
    EffortPoint,
    effort=st.text(max_size=12),
    cost_per_task=st.floats(min_value=1e-4, max_value=1e4),
    score=st.floats(min_value=0, max_value=100),
)

curves = st.builds(
    EffortCurve,
    model=st.text(max_size=24),
    release_date=st.just(""),
    points=st.lists(points, max_size=5).map(tuple),
)

layers = st.lists(
    st.builds(
        ChartLayer,
        name=st.text(max_size=24),
        curves=st.lists(curves, max_size=12).map(tuple),
    ),
    min_size=1,
    max_size=3,
)


views = st.builds(
    ChartView,
    active_layer=st.integers(0, 2),
    cursor=st.one_of(st.none(), st.integers(0, 13)),
    pinned_slots=st.frozensets(st.integers(0, 13), max_size=8),
)


@given(
    layers,
    views,
    st.floats(min_value=200, max_value=4000),
    st.floats(min_value=200, max_value=4000),
)
def test_any_layer_and_focus_yield_a_parsable_svg_with_one_circle_per_point(
    layer_list, view, width, height
):
    root = ElementTree.fromstring(chart_svg(layer_list, view, width, height))
    active_layer = view.active_layer

    drawn_points = [
        element
        for element in root.iter()
        if element.tag.endswith("circle") and element.get("class") == "point"
    ]
    active = layer_list[active_layer] if active_layer < len(layer_list) else None
    expected = sum(len(curve.points) for curve in active.curves) if active else 0
    assert len(drawn_points) == expected
