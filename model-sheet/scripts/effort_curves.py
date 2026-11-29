import json
import math
import re
import time
import urllib.error
import urllib.request
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path

LANGUAGE_MODELS_URL = "https://artificialanalysis.ai/api/v2/language/models/free"
CACHE_LIFETIME_SECONDS = 24 * 60 * 60
MAXIMUM_PAGES = 20
MAXIMUM_CURVES = 8
REQUEST_TIMEOUT_SECONDS = 20
EFFORT_SUFFIX = re.compile(r"^(.*?)\s*\(([^()]*)\)$")
DECORATION = re.compile(r"\([^()]*\)|\[[^\[\]]*\]|-free$")


class CurveDataUnavailable(Exception):
    pass


@dataclass(frozen=True)
class EffortPoint:
    effort: str
    cost_per_task: float
    intelligence: float


@dataclass(frozen=True)
class EffortCurve:
    model: str
    release_date: str
    points: tuple[EffortPoint, ...]


def number_at(entry: object, *path: str) -> float | None:
    value = entry
    for key in path:
        if not isinstance(value, dict):
            return None
        value = value.get(key)
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    try:
        number = float(value)
    except OverflowError:
        return None
    return number if math.isfinite(number) else None


def effort_curves(entries: Iterable[object]) -> list[EffortCurve]:
    points_by_model: dict[str, list[EffortPoint]] = {}
    release_date_by_model: dict[str, str] = {}
    for entry in entries:
        if not isinstance(entry, dict) or not isinstance(entry.get("name"), str):
            continue
        intelligence = number_at(
            entry, "evaluations", "artificial_analysis_intelligence_index"
        )
        cost_per_task = number_at(
            entry,
            "artificial_analysis_intelligence_index_cost",
            "cost_per_task",
            "total_cost",
        )
        if intelligence is None or cost_per_task is None or cost_per_task <= 0:
            continue
        suffixed = EFFORT_SUFFIX.match(entry["name"].strip())
        model, effort = suffixed.groups() if suffixed else (entry["name"].strip(), "")
        points_by_model.setdefault(model, []).append(
            EffortPoint(effort, cost_per_task, intelligence)
        )
        release_date = entry.get("release_date")
        if isinstance(release_date, str):
            release_date_by_model[model] = max(
                release_date, release_date_by_model.get(model, "")
            )
    return [
        EffortCurve(
            model,
            release_date_by_model.get(model, ""),
            tuple(sorted(points, key=lambda point: point.cost_per_task)),
        )
        for model, points in points_by_model.items()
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
        key=lambda curve: max(point.intelligence for point in curve.points),
        reverse=True,
    )
    return strongest_first[:MAXIMUM_CURVES]


def fetch_entries(api_key: str) -> list[object]:
    entries: list[object] = []
    for page in range(1, MAXIMUM_PAGES + 1):
        request = urllib.request.Request(
            f"{LANGUAGE_MODELS_URL}?page={page}", headers={"x-api-key": api_key}
        )
        with urllib.request.urlopen(
            request, timeout=REQUEST_TIMEOUT_SECONDS
        ) as response:
            body = json.load(response)
        entries.extend(body.get("data") or [])
        if not (body.get("pagination") or {}).get("has_more"):
            break
    return entries


def read_cached_entries(cache_file: Path) -> list[object] | None:
    try:
        entries = json.loads(cache_file.read_text())
    except (OSError, ValueError):
        return None
    return entries if isinstance(entries, list) else None


def current_entries(cache_file: Path, api_key_file: Path) -> list[object]:
    cached = read_cached_entries(cache_file)
    if cached is not None:
        if time.time() - cache_file.stat().st_mtime < CACHE_LIFETIME_SECONDS:
            return cached
    try:
        api_key = api_key_file.read_text().strip()
    except OSError:
        api_key = ""
    if not api_key:
        if cached is not None:
            return cached
        raise CurveDataUnavailable(f"no Artificial Analysis API key at {api_key_file}")
    try:
        entries = fetch_entries(api_key)
    except (
        urllib.error.URLError,
        TimeoutError,
        ValueError,
        AttributeError,
        TypeError,
    ) as failure:
        if cached is not None:
            return cached
        raise CurveDataUnavailable(f"benchmark fetch failed: {failure}") from failure
    cache_file.parent.mkdir(parents=True, exist_ok=True)
    temporary_file = cache_file.with_suffix(".partial")
    temporary_file.write_text(json.dumps(entries))
    temporary_file.replace(cache_file)
    return entries
