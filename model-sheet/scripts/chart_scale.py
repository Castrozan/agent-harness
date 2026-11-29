import math
from collections.abc import Sequence
from dataclasses import dataclass
from fractions import Fraction

from effort_curves import EffortPoint

LEFT_MARGIN = 80
RIGHT_MARGIN = 260
TOP_MARGIN = 92
BOTTOM_MARGIN = 110
DOMAIN_PADDING = 1.3
SCORE_STEP = 5


@dataclass(frozen=True)
class Scale:
    log_cost_low: float
    log_cost_high: float
    score_low: int
    score_high: int
    left: float
    right: float
    top: float
    bottom: float

    @staticmethod
    def fitting(points: Sequence[EffortPoint], width: float, height: float) -> "Scale":
        padding = math.log10(DOMAIN_PADDING)
        score_low = (
            math.floor(min(point.intelligence for point in points) / SCORE_STEP)
            * SCORE_STEP
        )
        score_high = (
            math.ceil(max(point.intelligence for point in points) / SCORE_STEP)
            * SCORE_STEP
        )
        return Scale(
            math.log10(min(point.cost_per_task for point in points)) - padding,
            math.log10(max(point.cost_per_task for point in points)) + padding,
            score_low,
            max(score_high, score_low + SCORE_STEP),
            LEFT_MARGIN,
            max(LEFT_MARGIN + 1, width - RIGHT_MARGIN),
            TOP_MARGIN,
            max(TOP_MARGIN + 1, height - BOTTOM_MARGIN),
        )

    def horizontal_at_log_cost(self, log_cost: float) -> float:
        share = (log_cost - self.log_cost_low) / (
            self.log_cost_high - self.log_cost_low
        )
        return self.left + share * (self.right - self.left)

    def horizontal(self, cost: float) -> float:
        return self.horizontal_at_log_cost(math.log10(cost))

    def vertical(self, score: float) -> float:
        share = float(
            (Fraction(score) - self.score_low) / (self.score_high - self.score_low)
        )
        return self.bottom - share * (self.bottom - self.top)
