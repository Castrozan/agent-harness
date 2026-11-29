import math
from collections.abc import Iterator, Sequence
from dataclasses import replace

from chart_data import ChartLayer
from chart_keys import key_hint_marks
from chart_legend import (
    DASH_PATTERN,
    SeriesStyle,
    legend_marks,
    marker_mark,
    readout_marks,
    series_style,
    tab_marks,
)
from chart_scale import LEFT_MARGIN, SCORE_STEP, Scale
from chart_text import EDGE_PADDING, text_element
from chart_view import ChartView
from effort_curves import MAXIMUM_CURVES, EffortCurve

MAXIMUM_SCORE_TICKS = 20
UNFOCUSED_COLOR = "#4a4a4a"
LABEL_OFFSET_ABOVE = -12
LABEL_OFFSET_BELOW = 20
STYLE = """
text { font-family: sans-serif; font-size: 14px; fill: #9c9c9c; }
text.title { font-size: 18px; fill: #efefef; }
text.bright { fill: #efefef; }
text.keycap { fill: #efefef; font-weight: bold; }
text.hint { fill: #c8c8c8; }
.grid { stroke: #303030; stroke-width: 1; }
.curve { fill: none; stroke-width: 2; }
"""
TITLE = "Model and effort"
SUBTITLE = (
    "Each curve is one model; each point is one effort level. "
    "Up is better, left is cheaper."
)
ATTRIBUTION = "Benchmark data: Artificial Analysis (artificialanalysis.ai)"
NO_DATA_NOTICE = "No data for this benchmark"
EMPTY_LAYER = ChartLayer("", ())


def cost_ticks(scale: Scale) -> list[tuple[float, float]]:
    ticks = []
    for exponent in range(
        math.floor(scale.log_cost_low), math.ceil(scale.log_cost_high) + 1
    ):
        for step in (1, 2, 5):
            log_cost = exponent + math.log10(step)
            value = float(f"{step}e{exponent}")
            if scale.log_cost_low <= log_cost <= scale.log_cost_high and (
                0 < value < math.inf
            ):
                ticks.append((scale.horizontal_at_log_cost(log_cost), value))
    return ticks


def axis_marks(scale: Scale) -> list[str]:
    span = scale.score_high - scale.score_low
    stride = max(1, math.ceil(span / SCORE_STEP / MAXIMUM_SCORE_TICKS))
    marks = []
    for score in range(scale.score_low, scale.score_high + 1, SCORE_STEP * stride):
        y = scale.vertical(score)
        marks.append(
            f'<line class="grid" x1="{scale.left:.1f}" x2="{scale.right:.1f}" '
            f'y1="{y:.1f}" y2="{y:.1f}"/>'
            + text_element(scale.left - 10, y + 5, str(score), anchor="end")
        )
    for x, value in cost_ticks(scale):
        marks.append(text_element(x, scale.bottom + 24, f"${value:g}", anchor="middle"))
    marks.append(
        text_element(
            (scale.left + scale.right) / 2,
            scale.bottom + 52,
            "cost per benchmark task, USD, log scale",
            anchor="middle",
        )
    )
    return marks


def curve_marks(
    scale: Scale, curve: EffortCurve, style: SeriesStyle, label_offset: float | None
) -> list[str]:
    if not curve.points:
        return []
    positions = [
        (scale.horizontal(point.cost_per_task), scale.vertical(point.score))
        for point in curve.points
    ]
    path = " ".join(f"{x:.1f},{y:.1f}" for x, y in positions)
    dash = f' stroke-dasharray="{DASH_PATTERN}"' if style.is_dashed else ""
    marks = [f'<polyline class="curve" stroke="{style.color}"{dash} points="{path}"/>']
    for point, (x, y) in zip(curve.points, positions, strict=True):
        marks.append(marker_mark(x, y, style, "point"))
        if label_offset is not None:
            marks.append(
                text_element(x, y + label_offset, point.effort, anchor="middle")
            )
    return marks


def unfocused_marks(
    scale: Scale, curves: Sequence[EffortCurve], focused_slots: frozenset[int]
) -> Iterator[str]:
    for slot, curve in enumerate(curves):
        if slot not in focused_slots:
            style = replace(series_style(slot), color=UNFOCUSED_COLOR)
            yield from curve_marks(scale, curve, style, None)


def focused_marks(
    scale: Scale, curves: Sequence[EffortCurve], focused_slots: frozenset[int]
) -> Iterator[str]:
    for slot in sorted(focused_slots):
        label_offset = LABEL_OFFSET_ABOVE if slot % 2 == 0 else LABEL_OFFSET_BELOW
        yield from curve_marks(scale, curves[slot], series_style(slot), label_offset)


def plot_marks(
    curves: Sequence[EffortCurve],
    highlighted_slots: frozenset[int],
    width: float,
    height: float,
) -> list[str]:
    points = [point for curve in curves for point in curve.points]
    if not points:
        return [text_element(width / 2, height / 2, NO_DATA_NOTICE, anchor="middle")]
    scale = Scale.fitting(points, width, height)
    focused_slots = highlighted_slots or frozenset(range(len(curves)))
    return [
        *axis_marks(scale),
        *unfocused_marks(scale, curves, focused_slots),
        *focused_marks(scale, curves, focused_slots),
    ]


def active_curves(
    layers: Sequence[ChartLayer], active_layer: int
) -> tuple[EffortCurve, ...]:
    layer = layers[active_layer] if 0 <= active_layer < len(layers) else EMPTY_LAYER
    return layer.curves[:MAXIMUM_CURVES]


def chart_svg(
    layers: Sequence[ChartLayer], view: ChartView, width: float, height: float
) -> str:
    curves = active_curves(layers, view.active_layer)
    visible_view = view.within(len(curves))
    marks = [
        text_element(LEFT_MARGIN, 28, TITLE, "title"),
        text_element(width - EDGE_PADDING, 28, ATTRIBUTION, anchor="end"),
        text_element(LEFT_MARGIN, 48, SUBTITLE),
        *tab_marks([layer.name for layer in layers], view.active_layer),
        *legend_marks(curves, visible_view, width),
        *plot_marks(curves, visible_view.highlighted_slots, width, height),
        *key_hint_marks(height),
    ]
    if visible_view.cursor is not None:
        marks.extend(
            readout_marks(
                curves[visible_view.cursor], visible_view.cursor, len(curves), width
            )
        )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width:g} {height:g}">'
        f"<style>{STYLE}</style>"
        f'<rect width="100%" height="100%" fill="#191919"/>'
        f"{''.join(marks)}</svg>"
    )
