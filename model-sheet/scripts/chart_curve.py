from collections.abc import Iterator

from chart_scale import Scale
from chart_series import DASH_PATTERN, SeriesStyle, marker_mark
from chart_text import text_element
from effort_curves import EffortCurve, EffortPoint

LABEL_OFFSET_ABOVE = -12
LABEL_OFFSET_BELOW = 20


def point_position(scale: Scale, point: EffortPoint) -> tuple[float, float]:
    return scale.horizontal(point.cost_per_task), scale.vertical(point.score)


def cheapest_point(curve: EffortCurve) -> EffortPoint:
    return min(curve.points, key=lambda point: point.cost_per_task)


def curve_line(scale: Scale, curve: EffortCurve, style: SeriesStyle) -> str:
    positions = [point_position(scale, point) for point in curve.points]
    path = " ".join(f"{x:.1f},{y:.1f}" for x, y in positions)
    dash = f' stroke-dasharray="{DASH_PATTERN}"' if style.is_dashed else ""
    return f'<polyline class="curve" stroke="{style.color}"{dash} points="{path}"/>'


def model_name_mark(scale: Scale, curve: EffortCurve, style: SeriesStyle) -> str:
    x, y = point_position(scale, cheapest_point(curve))
    name = text_element(x, y + LABEL_OFFSET_ABOVE, curve.model, "model", "middle")
    return f'<g color="{style.color}">{name}</g>'


def effort_label_marks(
    scale: Scale, curve: EffortCurve, alternating_offset: float
) -> Iterator[str]:
    name_bearing_point = cheapest_point(curve)
    for point in curve.points:
        x, y = point_position(scale, point)
        offset = (
            LABEL_OFFSET_BELOW if point is name_bearing_point else alternating_offset
        )
        yield text_element(x, y + offset, point.effort, anchor="middle")


def curve_marks(
    scale: Scale,
    curve: EffortCurve,
    style: SeriesStyle,
    effort_label_offset: float | None,
) -> list[str]:
    if not curve.points:
        return []
    marks = [curve_line(scale, curve, style)]
    for point in curve.points:
        marks.append(marker_mark(*point_position(scale, point), style, "point"))
    marks.append(model_name_mark(scale, curve, style))
    if effort_label_offset is not None:
        marks.extend(effort_label_marks(scale, curve, effort_label_offset))
    return marks
