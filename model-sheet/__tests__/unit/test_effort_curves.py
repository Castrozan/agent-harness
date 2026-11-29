from hypothesis import given
from hypothesis import strategies as st

from effort_curves import EffortPoint, effort_curves

SCORE_PATH = ("evaluations", "artificial_analysis_intelligence_index")

json_values = st.recursive(
    st.none() | st.booleans() | st.integers() | st.floats() | st.text(max_size=8),
    lambda children: (
        st.lists(children, max_size=4)
        | st.dictionaries(
            st.sampled_from(
                [
                    "name",
                    "evaluations",
                    "artificial_analysis_intelligence_index",
                    "artificial_analysis_intelligence_index_cost",
                    "cost_per_task",
                    "total_cost",
                ]
            )
            | st.text(max_size=8),
            children,
            max_size=4,
        )
    ),
    max_leaves=12,
)


def benchmark_entry(name, score, total_cost):
    return {
        "name": name,
        "evaluations": {"artificial_analysis_intelligence_index": score},
        "artificial_analysis_intelligence_index_cost": {
            "cost_per_task": {"total_cost": total_cost}
        },
    }


@given(st.lists(json_values, max_size=6))
def test_any_benchmark_entries_yield_only_curves_with_positive_costs(entries):
    for curve in effort_curves(entries, SCORE_PATH):
        assert curve.points
        assert all(point.cost_per_task > 0 for point in curve.points)


def test_efforts_of_one_model_become_one_curve_ordered_by_cost():
    entries = [
        benchmark_entry("Model X (high, default fallback)", 60.0, 4.0),
        benchmark_entry("Model X (low)", 40.0, 1.0),
    ]

    [curve] = effort_curves(entries, SCORE_PATH)

    assert curve.model == "Model X"
    assert curve.points == (
        EffortPoint("low", 1.0, 40.0),
        EffortPoint("high", 4.0, 60.0),
    )
