from hypothesis import given
from hypothesis import strategies as st

from decision_choice import DecisionRequest, Option, decide

FLOOR = 0.6
OPTIONS = ("retry", "retry-deeper", "escalate")
REQUEST = DecisionRequest(
    decision="next",
    instructions="Which next step?",
    context="A fix loop.",
    evidence="The test fails.",
    options=tuple(Option(option, f"{option} it") for option in OPTIONS),
    safest="escalate",
    floor=FLOOR,
    reason="the test still fails",
    guarded=False,
    summary="Iteration 1.",
)


@given(
    choice=st.sampled_from(["retry", "retry-deeper"]),
    confidence=st.floats(0, FLOOR, exclude_max=True),
    escalate_probability=st.floats(0, 1),
)
def test_a_thin_margin_follows_the_model_only_while_escalate_is_unlikely(
    choice, confidence, escalate_probability
):
    answer = {
        "name": "next",
        "type": "choice",
        "choice": choice,
        "confidence": confidence,
        "probabilities": [{"value": "escalate", "probability": escalate_probability}],
    }
    decision = decide(REQUEST, lambda *_: {"answers": [answer]}).decision
    if 1.0 - 2.0 * escalate_probability >= FLOOR:
        assert (decision.choice, decision.source) == (choice, "model")
    else:
        assert (decision.choice, decision.source) == ("escalate", "fallback")
