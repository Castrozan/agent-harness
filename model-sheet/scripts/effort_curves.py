import math
import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass

MAXIMUM_CURVES = 16
COST_PATH = (
    "artificial_analysis_intelligence_index_cost",
    "cost_per_task",
    "total_cost",
)
EFFORT_SUFFIX = re.compile(r"^(.*?)\s*\(([^()]*)\)$")
DECORATION = re.compile(r"\([^()]*\)|\[[^\[\]]*\]|-free$")


@dataclass(frozen=True)
class EffortPoint:
    effort: str
    cost_per_task: float
    score: float


@dataclass(frozen=True)
class EffortCurve:
    model: str
    release_date: str
    points: tuple[EffortPoint, ...]


@dataclass(frozen=True)
class EffortMeasurement:
    model: str
    release_date: str
    point: EffortPoint


def value_at(entry: object, path: Sequence[str]) -> object:
    value = entry
    for key in path:
        if not isinstance(value, dict):
            return None
        value = value.get(key)
    return value


def number_at(entry: object, path: Sequence[str]) -> float | None:
    value = value_at(entry, path)
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    try:
        number = float(value)
    except OverflowError:
        return None
    return number if math.isfinite(number) else None


def text_at(entry: object, key: str) -> str:
    value = value_at(entry, (key,))
    return value if isinstance(value, str) else ""


def task_cost(entry: object) -> float | None:
    cost = number_at(entry, COST_PATH)
    return cost if cost is not None and cost > 0 else None


def model_and_effort(name: str) -> tuple[str, str]:
    suffixed = EFFORT_SUFFIX.match(name.strip())
    if not suffixed:
        return name.strip(), ""
    model, variant = suffixed.groups()
    return model, variant.split(",")[0].strip()


def effort_measurement(
    entry: object, score_path: Sequence[str]
) -> EffortMeasurement | None:
    name = text_at(entry, "name")
    score = number_at(entry, score_path)
    cost_per_task = task_cost(entry)
    if not name or score is None or cost_per_task is None:
        return None
    model, effort = model_and_effort(name)
    return EffortMeasurement(
        model,
        text_at(entry, "release_date"),
        EffortPoint(effort, cost_per_task, score),
    )


def curve_of(model: str, measurements: Sequence[EffortMeasurement]) -> EffortCurve:
    return EffortCurve(
        model,
        max(measurement.release_date for measurement in measurements),
        tuple(
            sorted(
                (measurement.point for measurement in measurements),
                key=lambda point: point.cost_per_task,
            )
        ),
    )


def effort_curves(
    entries: Iterable[object], score_path: Sequence[str]
) -> list[EffortCurve]:
    measurements_by_model: dict[str, list[EffortMeasurement]] = {}
    for entry in entries:
        measurement = effort_measurement(entry, score_path)
        if measurement is not None:
            measurements_by_model.setdefault(measurement.model, []).append(measurement)
    return [
        curve_of(model, measurements)
        for model, measurements in measurements_by_model.items()
    ]


def comparable_name(identifier: str) -> str:
    undecorated = DECORATION.sub("", identifier.rsplit("/", 1)[-1])
    return "".join(
        character for character in undecorated.lower() if character.isalnum()
    )


def curves_for_models(
    models: Iterable[str], curves: Sequence[EffortCurve]
) -> list[EffortCurve]:
    selected: dict[str, EffortCurve] = {}
    for model in models:
        wanted = comparable_name(model)
        if not wanted:
            continue
        matches = [
            curve for curve in curves if comparable_name(curve.model) == wanted
        ] or [curve for curve in curves if wanted in comparable_name(curve.model)]
        if matches:
            newest = max(matches, key=lambda curve: curve.release_date)
            selected[newest.model] = newest
    strongest_first = sorted(
        selected.values(),
        key=lambda curve: max(point.score for point in curve.points),
        reverse=True,
    )
    return strongest_first[:MAXIMUM_CURVES]
