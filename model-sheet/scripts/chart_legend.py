from collections.abc import Sequence
from dataclasses import dataclass

from chart_scale import LEFT_MARGIN, RIGHT_MARGIN, TOP_MARGIN
from chart_text import CHARACTER_WIDTH, text_element
from chart_view import ChartView
from effort_curves import EffortCurve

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
BRIGHT_COLOR = "#efefef"
SURFACE_COLOR = "#191919"
DASH_PATTERN = "7 5"
MARKER_RADIUS = 6
PIN_RING_RADIUS = 10
CURSOR_MARKER = "▸"
LEGEND_ROW_HEIGHT = 26
LEGEND_INSET = 24
LEGEND_BASELINE_OFFSET = 5
EMPTY_SLOT_OPACITY = 0.35
READOUT_GAP = 34
READOUT_COST_COLUMN = 170
READOUT_SCORE_COLUMN = 226
TAB_GAP = 32
TAB_BASELINE_OFFSET = 38
TAB_UNDERLINE_OFFSET = 6
TAB_UNDERLINE_CHARACTER_WIDTH = 7.4
CENT = 0.01


def legend_left(width: float) -> float:
    return width - RIGHT_MARGIN + LEGEND_INSET


def legend_row_baseline(row: int) -> float:
    return TOP_MARGIN + LEGEND_BASELINE_OFFSET + row * LEGEND_ROW_HEIGHT


@dataclass(frozen=True)
class SeriesStyle:
    color: str
    is_dashed: bool


def series_style(slot: int) -> SeriesStyle:
    return SeriesStyle(
        SERIES_COLORS[slot % len(SERIES_COLORS)], slot >= len(SERIES_COLORS)
    )


def marker_mark(x: float, y: float, style: SeriesStyle, css_class: str = "") -> str:
    class_attribute = f' class="{css_class}"' if css_class else ""
    fill = SURFACE_COLOR if style.is_dashed else style.color
    stroke = style.color if style.is_dashed else SURFACE_COLOR
    return (
        f'<circle{class_attribute} cx="{x:.1f}" cy="{y:.1f}" r="{MARKER_RADIUS}" '
        f'fill="{fill}" style="stroke:{stroke};stroke-width:2"/>'
    )


def legend_name_class(slot: int, highlighted_slots: frozenset[int]) -> str:
    return "bright" if not highlighted_slots or slot in highlighted_slots else ""


def legend_entry(slot: int, curve: EffortCurve, view: ChartView, left: float) -> str:
    baseline = legend_row_baseline(slot)
    entry = marker_mark(left + 26, baseline - 5, series_style(slot)) + text_element(
        left + 40,
        baseline,
        curve.model,
        legend_name_class(slot, view.highlighted_slots),
    )
    if slot in view.pinned_slots:
        entry += (
            f'<circle cx="{left + 26:.1f}" cy="{baseline - 5:.1f}" '
            f'r="{PIN_RING_RADIUS}" fill="none" stroke="{BRIGHT_COLOR}" '
            f'stroke-width="1.5"/>'
        )
    if not curve.points:
        entry = f'<g opacity="{EMPTY_SLOT_OPACITY}">{entry}</g>'
    if slot == view.cursor:
        entry += text_element(left, baseline, CURSOR_MARKER, "bright")
    return entry


def legend_marks(
    curves: Sequence[EffortCurve], view: ChartView, width: float
) -> list[str]:
    left = legend_left(width)
    return [legend_entry(slot, curve, view, left) for slot, curve in enumerate(curves)]


def format_cost(cost: float) -> str:
    return f"${cost:.4f}" if cost < CENT else f"${cost:.2f}"


def readout_marks(
    curve: EffortCurve, slot: int, row_count: int, width: float
) -> list[str]:
    if not curve.points:
        return []
    left = legend_left(width)
    header = legend_row_baseline(row_count) + READOUT_GAP
    marks = [
        marker_mark(left + 6, header - 5, series_style(slot))
        + text_element(left + 20, header, curve.model, "bright")
    ]
    cheapest_first = sorted(curve.points, key=lambda point: point.cost_per_task)
    for row, point in enumerate(cheapest_first, start=1):
        baseline = header + row * LEGEND_ROW_HEIGHT
        marks.append(
            text_element(left, baseline, point.effort)
            + text_element(
                left + READOUT_COST_COLUMN,
                baseline,
                format_cost(point.cost_per_task),
                anchor="end",
            )
            + text_element(
                left + READOUT_SCORE_COLUMN,
                baseline,
                f"{point.score:.1f}",
                anchor="end",
            )
        )
    return marks


def tab_marks(layer_names: Sequence[str], active_layer: int) -> list[str]:
    marks = []
    x = float(LEFT_MARGIN)
    baseline = TOP_MARGIN - TAB_BASELINE_OFFSET
    for index, name in enumerate(layer_names):
        is_active = index == active_layer
        marks.append(text_element(x, baseline, name, "bright" if is_active else ""))
        if is_active:
            underline_end = x + len(name) * TAB_UNDERLINE_CHARACTER_WIDTH
            marks.append(
                f'<line stroke="{BRIGHT_COLOR}" stroke-width="2" x1="{x:.1f}" '
                f'x2="{underline_end:.1f}" y1="{baseline + TAB_UNDERLINE_OFFSET:.1f}" '
                f'y2="{baseline + TAB_UNDERLINE_OFFSET:.1f}"/>'
            )
        x += len(name) * CHARACTER_WIDTH + TAB_GAP
    return marks
