from collections.abc import Iterable, Mapping
from pathlib import Path

from effort_curves import (
    CurveDataUnavailable,
    EffortCurve,
    current_entries,
    curves_for_models,
    effort_curves,
)

CACHE_DIRECTORY_NAME = "model-sheet"
BENCHMARK_CACHE_NAME = "benchmark-models.json"
API_KEY_RELATIVE_PATH = Path(".secrets/artificial-analysis-api-key")


def declared_models(lineup: Mapping, favorite_identifiers: Iterable[str]) -> list[str]:
    models = [
        model
        for provider_models in lineup["tierModels"].values()
        for model in provider_models.values()
    ]
    models.extend(
        model
        for role in lineup["pinnedRoles"].values()
        for model in role["otherHarnessModels"].values()
    )
    models.extend(lineup["localModels"])
    models.extend(favorite_identifiers)
    return models


def cache_directory(environment: Mapping[str, str]) -> Path:
    cache_home = environment.get("XDG_CACHE_HOME") or str(Path.home() / ".cache")
    return Path(cache_home) / CACHE_DIRECTORY_NAME


def load_curves(
    lineup: Mapping,
    favorite_identifiers: Iterable[str],
    environment: Mapping[str, str],
) -> tuple[list[EffortCurve], str]:
    models = declared_models(lineup, favorite_identifiers)
    try:
        entries = current_entries(
            cache_directory(environment) / BENCHMARK_CACHE_NAME,
            Path.home() / API_KEY_RELATIVE_PATH,
        )
    except CurveDataUnavailable as unavailable:
        return [], str(unavailable)
    return curves_for_models(models, effort_curves(entries)), ""
