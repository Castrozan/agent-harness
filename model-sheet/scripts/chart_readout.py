from dataclasses import dataclass

from chart_scale import TOP_MARGIN
from chart_series import BRIGHT_COLOR, SeriesStyle, marker_mark
from chart_text import NO_DATA_NOTICE, text_element
from effort_curves import EffortCurve

READOUT_WIDTH = 240
READOUT_ROW_HEIGHT = 26
READOUT_BASELINE_OFFSET = 5
READOUT_COST_COLUMN = 170
READOUT_SCORE_COLUMN = 226
PIN_RING_RADIUS = 10
CENT = 0.01


@dataclass(frozen=True)
class ReadoutSubject:
    curve: EffortCurve
    style: SeriesStyle
    is_pinned: bool


def format_cost(cost: float) -> str:
    return f"${cost:.4f}" if cost < CENT else f"${cost:.2f}"


def header_mark(subject: ReadoutSubject, left: float, baseline: float) -> str:
    header = marker_mark(left + 6, baseline - 5, subject.style) + text_element(
        left + 20, baseline, subject.curve.model, "bright"
    )
    if subject.is_pinned:
        header += (
            f'<circle cx="{left + 6:.1f}" cy="{baseline - 5:.1f}" '
            f'r="{PIN_RING_RADIUS}" fill="none" stroke="{BRIGHT_COLOR}" '
            f'stroke-width="1.5"/>'
        )
    return header


def readout_marks(subject: ReadoutSubject, width: float) -> list[str]:
    left = width - READOUT_WIDTH
    header = TOP_MARGIN + READOUT_BASELINE_OFFSET
    marks = [header_mark(subject, left, header)]
    if not subject.curve.points:
        marks.append(text_element(left, header + READOUT_ROW_HEIGHT, NO_DATA_NOTICE))
        return marks
    cheapest_first = sorted(subject.curve.points, key=lambda point: point.cost_per_task)
    for row, point in enumerate(cheapest_first, start=1):
        baseline = header + row * READOUT_ROW_HEIGHT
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
