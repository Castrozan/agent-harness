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


def elements_of_class(root, tag, css_class):
    return [
        element
        for element in root.iter()
        if element.tag.endswith(tag) and element.get("class") == css_class
    ]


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

    active = layer_list[active_layer] if active_layer < len(layer_list) else None
    active_curves = active.curves if active else ()
    assert len(elements_of_class(root, "circle", "point")) == sum(
        len(curve.points) for curve in active_curves
    )
    assert len(elements_of_class(root, "text", "model")) == sum(
        1 for curve in active_curves if curve.points
    )


@given(
    st.builds(
        EffortCurve,
        model=st.just("model"),
        release_date=st.just(""),
        points=st.lists(points, min_size=1, max_size=5).map(tuple),
    ),
    st.floats(min_value=200, max_value=4000),
    st.floats(min_value=200, max_value=4000),
)
def test_the_model_name_sits_above_the_cheapest_point_of_its_curve(
    curve, width, height
):
    layer = ChartLayer("benchmark", (curve,))
    root = ElementTree.fromstring(chart_svg([layer], ChartView(), width, height))

    (name,) = elements_of_class(root, "text", "model")
    circles = elements_of_class(root, "circle", "point")
    leftmost = min(float(circle.get("cx")) for circle in circles)
    assert float(name.get("x")) == leftmost
    assert any(
        float(circle.get("cx")) == leftmost
        and float(name.get("y")) < float(circle.get("cy"))
        for circle in circles
    )
