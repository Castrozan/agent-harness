from xml.etree import ElementTree

from hypothesis import given
from hypothesis import strategies as st

from chart_image import MAXIMUM_CURVES, chart_svg
from effort_curves import EffortCurve, EffortPoint

points = st.builds(
    EffortPoint,
    effort=st.text(max_size=12),
    cost_per_task=st.floats(min_value=1e-4, max_value=1e4),
    intelligence=st.floats(min_value=0, max_value=100),
)

curves = st.builds(
    EffortCurve,
    model=st.text(max_size=24),
    release_date=st.just(""),
    points=st.lists(points, min_size=1, max_size=5).map(tuple),
)


@given(
    st.lists(curves, min_size=1, max_size=10),
    st.floats(min_value=200, max_value=4000),
    st.floats(min_value=200, max_value=4000),
)
def test_any_curves_yield_a_parsable_svg_with_one_circle_per_point(
    curve_list, width, height
):
    root = ElementTree.fromstring(chart_svg(curve_list, width, height))

    drawn_points = [
        element
        for element in root.iter()
        if element.tag.endswith("circle") and element.get("class") == "point"
    ]
    assert len(drawn_points) == sum(
        len(curve.points) for curve in curve_list[:MAXIMUM_CURVES]
    )
