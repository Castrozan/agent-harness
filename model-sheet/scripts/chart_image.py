import html
import math
from collections.abc import Sequence

from chart_scale import LEFT_MARGIN, SCORE_STEP, Scale
from effort_curves import EffortCurve

MAXIMUM_SCORE_TICKS = 40
CHARACTER_WIDTH = 8
EDGE_PADDING = 24
SERIES_COLORS = (
    "#338ced",
    "#e76624",
    "#00a888",
    "#d28e05",
    "#e24d8b",
    "#0aac23",
    "#9887ef",
    "#eb6263",
)
MAXIMUM_CURVES = len(SERIES_COLORS)
STYLE = """
text { font-family: sans-serif; font-size: 14px; fill: #9c9c9c; }
text.title { font-size: 18px; fill: #efefef; }
text.model { font-size: 15px; fill: #efefef; }
.grid { stroke: #303030; stroke-width: 1; }
.curve { fill: none; stroke-width: 2; }
.point { stroke: #191919; stroke-width: 2; }
"""
TITLE = "Model and effort"
SUBTITLE = (
    "Each curve is one model; each point is one effort level. "
    "Up is smarter, left is cheaper."
)
ATTRIBUTION = "Benchmark data: Artificial Analysis (artificialanalysis.ai)"


def escaped(text: str) -> str:
    return html.escape(
        "".join(character if character.isprintable() else " " for character in text)
    )


def text_element(
    x: float, y: float, content: str, css_class: str = "", anchor: str = "start"
) -> str:
    class_attribute = f' class="{css_class}"' if css_class else ""
    return (
        f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}"{class_attribute}>'
        f"{escaped(content)}</text>"
    )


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
    marks.append(text_element(scale.left, scale.top - 14, "intelligence index"))
    return marks


def curve_marks(scale: Scale, curve: EffortCurve, slot: int) -> list[str]:
    color = SERIES_COLORS[slot - 1]
    positions = [
        (scale.horizontal(point.cost_per_task), scale.vertical(point.intelligence))
        for point in curve.points
    ]
    path = " ".join(f"{x:.1f},{y:.1f}" for x, y in positions)
    marks = [f'<polyline class="curve" stroke="{color}" points="{path}"/>']
    label_offset = -12 if slot % 2 else 20
    for point, (x, y) in zip(curve.points, positions):
        marks.append(
            f'<circle class="point" fill="{color}" cx="{x:.1f}" cy="{y:.1f}" r="6"/>'
            + text_element(x, y + label_offset, point.effort, anchor="middle")
        )
    last_x, last_y = positions[-1]
    marks.append(text_element(last_x + 14, last_y + 5, curve.model, "model"))
    return marks


def footer_marks(
    curves: Sequence[EffortCurve], width: float, height: float
) -> list[str]:
    row = height - 28
    attribution_start = width - EDGE_PADDING - len(ATTRIBUTION) * CHARACTER_WIDTH
    marks = [text_element(width - EDGE_PADDING, row, ATTRIBUTION, anchor="end")]
    x = float(LEFT_MARGIN)
    for slot, curve in enumerate(curves, start=1):
        entry_width = 22 + len(curve.model) * CHARACTER_WIDTH
        if x + entry_width > attribution_start - EDGE_PADDING:
            break
        marks.append(
            f'<circle cx="{x + 6:.1f}" cy="{row - 5:.1f}" r="6" '
            f'fill="{SERIES_COLORS[slot - 1]}"/>'
            + text_element(x + 18, row, curve.model)
        )
        x += entry_width + EDGE_PADDING
    return marks


def chart_svg(curves: Sequence[EffortCurve], width: float, height: float) -> str:
    drawable = [curve for curve in curves[:MAXIMUM_CURVES] if curve.points]
    scale = Scale.fitting(
        [point for curve in drawable for point in curve.points], width, height
    )
    marks = [
        text_element(LEFT_MARGIN, 28, TITLE, "title"),
        text_element(LEFT_MARGIN, 48, SUBTITLE),
        *axis_marks(scale),
    ]
    for slot, curve in enumerate(drawable, start=1):
        marks.extend(curve_marks(scale, curve, slot))
    marks.extend(footer_marks(drawable, width, height))
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width:g} {height:g}">'
        f"<style>{STYLE}</style>"
        f'<rect width="100%" height="100%" fill="#191919"/>'
        f"{''.join(marks)}</svg>"
    )
