import json
import os
import sys
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

from chart_data import ChartLayer, load_layers
from chart_readout import format_cost
from chart_window import show_chart_window

SELECTION_RULE = (
    "Pick the cheapest tier and effort that reliably finishes the job. "
    "Lower the effort before lowering the tier."
)
UNSET = "-"
NO_MEASURED_MODELS = "no declared model has benchmark measurements"
MAP_RULE = (
    "One row per model and effort. Take the cheapest row whose intelligence the "
    "job needs, or the faster row when latency matters more than depth."
)


@dataclass(frozen=True)
class FavoriteModel:
    identifier: str
    variant: str


def format_table(headers: Sequence[str], rows: Sequence[Sequence[str]]) -> list[str]:
    lines = [headers, *rows]
    widths = [
        max(len(line[column]) for line in lines) for column in range(len(headers))
    ]
    return [
        "  ".join(
            cell.ljust(width) for cell, width in zip(line, widths, strict=True)
        ).rstrip()
        for line in lines
    ]


def pinned_role_table(
    pinned_roles: Mapping[str, Mapping], tier_names: Sequence[str]
) -> list[str]:
    def cost_order(named_role: tuple[str, Mapping]) -> tuple[int, str]:
        name, role = named_role
        tier = role["tier"]
        rank = tier_names.index(tier) if tier in tier_names else len(tier_names)
        return rank, name

    rows = [
        [
            role["job"],
            name,
            role["tier"] or UNSET,
            role["reasoningEffort"] or UNSET,
            ", ".join(
                f"{harness} {model}"
                for harness, model in sorted(role["otherHarnessModels"].items())
            ),
        ]
        for name, role in sorted(pinned_roles.items(), key=cost_order)
    ]
    return format_table(["JOB", "ROLE", "TIER", "EFFORT", "OTHER HARNESSES"], rows)


def tier_model_table(
    tier_models: Mapping[str, Mapping[str, str]], tier_names: Sequence[str]
) -> list[str]:
    providers = sorted(tier_models)
    rows = [
        [tier, *(tier_models[provider][tier] for provider in providers)]
        for tier in tier_names
    ]
    return format_table(["TIER", *(provider.upper() for provider in providers)], rows)


def local_model_table(local_models: Mapping[str, Mapping]) -> list[str]:
    rows = [
        [model, str(local_models[model]["contextWindow"])]
        for model in sorted(local_models)
    ]
    return format_table(["LOCAL MODEL", "CONTEXT"], rows)


def favorite_model_table(favorites: Sequence[FavoriteModel]) -> list[str]:
    rows = [[favorite.identifier, favorite.variant] for favorite in favorites]
    return format_table(["OPENCODE FAVORITE", "EFFORT"], rows)


def read_json_object(file: Path) -> dict:
    try:
        value = json.loads(file.read_text())
    except (OSError, ValueError):
        return {}
    return value if isinstance(value, dict) else {}


def favorite_identifier(favorite: object) -> str | None:
    if not isinstance(favorite, dict):
        return None
    provider = favorite.get("providerID")
    model = favorite.get("modelID")
    if not isinstance(provider, str) or not isinstance(model, str):
        return None
    return f"{provider}/{model}"


def saved_variant(variants: object, identifier: str) -> str:
    variant = variants.get(identifier) if isinstance(variants, dict) else None
    return variant if isinstance(variant, str) else UNSET


def read_opencode_favorites(state_file: Path) -> list[FavoriteModel]:
    state = read_json_object(state_file)
    declared_favorites = state.get("favorite")
    if not isinstance(declared_favorites, list):
        return []
    identifiers = filter(None, map(favorite_identifier, declared_favorites))
    return [
        FavoriteModel(identifier, saved_variant(state.get("variant"), identifier))
        for identifier in identifiers
    ]


def render_model_sheet(lineup: Mapping, favorites: Sequence[FavoriteModel]) -> str:
    tier_names = lineup["tierNames"]
    sections = [[SELECTION_RULE]]
    if lineup["pinnedRoles"]:
        sections.append(pinned_role_table(lineup["pinnedRoles"], tier_names))
    if lineup["tierModels"]:
        sections.append(tier_model_table(lineup["tierModels"], tier_names))
    if favorites:
        sections.append(favorite_model_table(favorites))
    if lineup["localModels"]:
        sections.append(local_model_table(lineup["localModels"]))
    return "\n\n".join("\n".join(section) for section in sections) + "\n"


def model_map_rows(layers: Sequence[ChartLayer]) -> list[list[str]]:
    first_layer, *later_layers = layers
    rows = []
    for position, curve in enumerate(first_layer.curves):
        later_scores = [
            {
                point.effort: f"{point.score:.0f}"
                for point in layer.curves[position].points
            }
            for layer in later_layers
        ]
        rows.extend(
            [
                curve.model,
                point.effort or UNSET,
                f"{point.score:.0f}",
                *(scores.get(point.effort, UNSET) for scores in later_scores),
                format_cost(point.cost_per_task),
            ]
            for point in curve.points
        )
    return rows


def render_model_map(layers: Sequence[ChartLayer], notice: str) -> str:
    if not layers:
        return f"{notice or NO_MEASURED_MODELS}\n"
    benchmark_names = [layer.name.upper() for layer in layers]
    headers = ["MODEL", "EFFORT", *benchmark_names, "COST/TASK"]
    table = format_table(headers, model_map_rows(layers))
    return "\n".join([MAP_RULE, "", *table]) + "\n"


def opencode_state_file(environment: Mapping[str, str]) -> Path:
    state_home = environment.get("XDG_STATE_HOME") or str(Path.home() / ".local/state")
    return Path(state_home) / "opencode" / "model.json"


def main(arguments: Sequence[str]) -> int:
    lineup = json.loads(Path(arguments[0]).read_text())
    favorites = read_opencode_favorites(opencode_state_file(os.environ))
    options = arguments[1:]
    if "--map" not in options and "--chart" not in options:
        sys.stdout.write(render_model_sheet(lineup, favorites))
        return 0
    layers, notice = load_layers(
        lineup, [favorite.identifier for favorite in favorites], os.environ
    )
    if "--chart" in options and sys.stdin.isatty() and sys.stdout.isatty():
        show_chart_window(layers, notice)
        return 0
    sys.stdout.write(render_model_map(layers, notice))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
