import json

from hypothesis import given
from hypothesis import strategies as st

from chart_data import ChartLayer, model_map_records
from effort_curves import EffortCurve, EffortPoint
from model_sheet import (
    FavoriteModel,
    read_opencode_favorites,
    render_model_map,
    render_model_sheet,
)

TIER_NAMES = ["fable", "opus", "sonnet", "haiku"]

identifiers = st.text(
    alphabet=st.characters(min_codepoint=33, max_codepoint=126),
    min_size=1,
    max_size=24,
)

pinned_roles = st.dictionaries(
    identifiers,
    st.fixed_dictionaries(
        {
            "job": identifiers,
            "tier": st.none() | st.sampled_from(TIER_NAMES) | identifiers,
            "reasoningEffort": st.none() | identifiers,
            "otherHarnessModels": st.dictionaries(identifiers, identifiers, max_size=3),
        }
    ),
    max_size=4,
)

tier_models = st.dictionaries(
    identifiers,
    st.fixed_dictionaries({tier: identifiers for tier in TIER_NAMES}),
    max_size=3,
)

local_models = st.dictionaries(
    identifiers,
    st.fixed_dictionaries({"contextWindow": st.integers(min_value=1)}),
    max_size=3,
)

lineups = st.fixed_dictionaries(
    {
        "tierNames": st.just(TIER_NAMES),
        "pinnedRoles": pinned_roles,
        "tierModels": tier_models,
        "localModels": local_models,
    }
)

favorite_models = st.lists(
    st.builds(FavoriteModel, identifier=identifiers, variant=identifiers), max_size=4
)

json_values = st.recursive(
    st.none() | st.booleans() | st.integers() | st.text(max_size=8),
    lambda children: (
        st.lists(children, max_size=4)
        | st.dictionaries(
            st.sampled_from(["favorite", "variant", "providerID", "modelID"])
            | st.text(max_size=8),
            children,
            max_size=4,
        )
    ),
    max_leaves=12,
)


@given(lineups, favorite_models)
def test_every_declared_model_and_effort_reaches_the_sheet(lineup, favorites):
    sheet = render_model_sheet(lineup, favorites)

    for role in lineup["pinnedRoles"].values():
        assert role["job"] in sheet
        for declared in (role["tier"], role["reasoningEffort"]):
            assert declared is None or declared in sheet
        for model in role["otherHarnessModels"].values():
            assert model in sheet
    for provider_models in lineup["tierModels"].values():
        for model in provider_models.values():
            assert model in sheet
    for model in lineup["localModels"]:
        assert model in sheet
    for favorite in favorites:
        assert favorite.identifier in sheet
        assert favorite.variant in sheet


@given(json_values)
def test_any_opencode_state_yields_only_well_formed_favorites(tmp_path_factory, state):
    state_file = tmp_path_factory.mktemp("opencode") / "model.json"
    state_file.write_text(json.dumps(state))

    for favorite in read_opencode_favorites(state_file):
        assert "/" in favorite.identifier
        assert isinstance(favorite.variant, str)


def test_favorite_carries_its_saved_variant(tmp_path):
    state_file = tmp_path / "model.json"
    state_file.write_text(
        json.dumps(
            {
                "favorite": [
                    {"providerID": "opencode-go", "modelID": "qwen4-max"},
                    {"providerID": "opencode", "modelID": "big-pickle"},
                ],
                "variant": {"opencode/big-pickle": "max"},
            }
        )
    )

    assert read_opencode_favorites(state_file) == [
        FavoriteModel("opencode-go/qwen4-max", "-"),
        FavoriteModel("opencode/big-pickle", "max"),
    ]


def test_absent_or_corrupt_opencode_state_yields_no_favorites(tmp_path):
    corrupt_state_file = tmp_path / "model.json"
    corrupt_state_file.write_text("{not json")

    assert read_opencode_favorites(tmp_path / "missing.json") == []
    assert read_opencode_favorites(corrupt_state_file) == []

    intelligence = EffortCurve(
        "Fable",
        "2026-01-01",
        (EffortPoint("low", 3.0, 54.0), EffortPoint("max", 25.0, 65.0)),
    )
    speed = EffortCurve("Fable", "2026-01-01", (EffortPoint("low", 3.0, 80.0),))
    records = model_map_records(
        (ChartLayer("Intelligence", (intelligence,)), ChartLayer("Speed", (speed,)))
    )
    assert records[1] == {
        "model": "Fable",
        "effort": "max",
        "Intelligence": 65.0,
        "Speed": None,
        "cost per task": 25.0,
    }
    model_map = render_model_map(records).splitlines()
    assert model_map[2].split() == [
        "MODEL",
        "EFFORT",
        "INTELLIGENCE",
        "SPEED",
        "COST",
        "PER",
        "TASK",
    ]
    assert model_map[3].split() == ["Fable", "low", "54", "80", "$3.00"]
    assert model_map[4].split() == ["Fable", "max", "65", "-", "$25.00"]
