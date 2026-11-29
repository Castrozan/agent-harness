from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

from benchmark_source import CurveDataUnavailable, current_entries
from effort_curves import EffortCurve, curves_for_models, effort_curves

CACHE_DIRECTORY_NAME = "model-sheet"
BENCHMARK_CACHE_NAME = "benchmark-models.json"
API_KEY_RELATIVE_PATH = Path(".secrets/artificial-analysis-api-key")


@dataclass(frozen=True)
class Benchmark:
    name: str
    score_path: tuple[str, ...]


@dataclass(frozen=True)
class ChartLayer:
    name: str
    curves: tuple[EffortCurve, ...]


BENCHMARKS = (
    Benchmark(
        "Intelligence index",
        ("evaluations", "artificial_analysis_intelligence_index"),
    ),
    Benchmark(
        "Engineering index",
        ("evaluations", "artificial_analysis_engineering_index"),
    ),
    Benchmark(
        "Output tokens per second",
        ("performance_v3", "mean_output_tokens_per_second"),
    ),
)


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


def chart_layers(
    models: Iterable[str], entries: Sequence[object]
) -> tuple[ChartLayer, ...]:
    first_benchmark, *later_benchmarks = BENCHMARKS
    selected = curves_for_models(
        models, effort_curves(entries, first_benchmark.score_path)
    )
    if not selected:
        return ()
    layers = [ChartLayer(first_benchmark.name, tuple(selected))]
    for benchmark in later_benchmarks:
        curve_by_model = {
            curve.model: curve for curve in effort_curves(entries, benchmark.score_path)
        }
        layers.append(
            ChartLayer(
                benchmark.name,
                tuple(
                    curve_by_model.get(
                        curve.model, EffortCurve(curve.model, curve.release_date, ())
                    )
                    for curve in selected
                ),
            )
        )
    return tuple(layers)


def load_layers(
    lineup: Mapping,
    favorite_identifiers: Iterable[str],
    environment: Mapping[str, str],
) -> tuple[tuple[ChartLayer, ...], str]:
    models = declared_models(lineup, favorite_identifiers)
    try:
        entries = current_entries(
            cache_directory(environment) / BENCHMARK_CACHE_NAME,
            Path.home() / API_KEY_RELATIVE_PATH,
        )
    except CurveDataUnavailable as unavailable:
        return (), str(unavailable)
    return chart_layers(models, entries), ""
