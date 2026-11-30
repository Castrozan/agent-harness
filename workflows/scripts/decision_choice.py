import dataclasses
import math
import time
from collections.abc import Callable

ASK_ERRORS = (OSError, ValueError, TimeoutError)

Ask = Callable[[list[dict], list[dict]], object]


@dataclasses.dataclass(frozen=True)
class Option:
    identifier: str
    description: str


@dataclasses.dataclass(frozen=True)
class DecisionRequest:
    decision: str
    instructions: str
    context: str
    evidence: str
    options: tuple[Option, ...]
    safest: str
    floor: float
    reason: str
    guarded: bool
    summary: str

    @property
    def identifiers(self) -> tuple[str, ...]:
        return tuple(option.identifier for option in self.options)


@dataclasses.dataclass(frozen=True)
class Decision:
    choice: str
    confidence: float
    source: str
    why: str


@dataclasses.dataclass(frozen=True)
class Consultation:
    decision: Decision
    model_calls: int
    latency_milliseconds: int
    input_tokens: int


def input_messages(request: DecisionRequest) -> list[dict]:
    return [
        {"role": "developer", "content": request.context},
        {"role": "user", "content": request.evidence},
    ]


def questions(request: DecisionRequest) -> list[dict]:
    choices = [
        {"value": option.identifier, "description": option.description}
        for option in request.options
    ]
    return [
        {
            "type": "choice",
            "name": request.decision,
            "instructions": request.instructions,
            "choices": choices,
        }
    ]


def named_answer(replied: object, name: str) -> dict:
    answers = replied.get("answers") if isinstance(replied, dict) else None
    if not isinstance(answers, list):
        return {}
    return next(
        (
            answer
            for answer in answers
            if isinstance(answer, dict) and answer.get("name") == name
        ),
        {},
    )


def unit_interval(value: object) -> float | None:
    if isinstance(value, bool) or not isinstance(value, int | float):
        return None
    if not math.isfinite(value) or not 0.0 <= value <= 1.0:
        return None
    return float(value)


def confidence_of(answer: dict) -> float | None:
    return unit_interval(answer.get("confidence"))


def probability_of(answer: dict, identifier: str) -> float | None:
    probabilities = answer.get("probabilities")
    if not isinstance(probabilities, list):
        return None
    return next(
        (
            unit_interval(entry.get("probability"))
            for entry in probabilities
            if isinstance(entry, dict) and entry.get("value") == identifier
        ),
        None,
    )


def confidence_against_safest(
    request: DecisionRequest, answer: dict, choice: str
) -> float | None:
    safest_probability = probability_of(answer, request.safest)
    if choice == request.safest or safest_probability is None:
        return None
    return 1.0 - safest_probability


def reported_input_tokens(replied: object) -> object:
    usage = replied.get("usage") if isinstance(replied, dict) else None
    return usage.get("input_tokens") if isinstance(usage, dict) else None


def input_tokens(replied: object) -> int:
    tokens = reported_input_tokens(replied)
    if isinstance(tokens, bool) or not isinstance(tokens, int) or tokens < 0:
        return 0
    return tokens


def fallback(request: DecisionRequest, miss: str) -> Decision:
    return Decision(
        request.safest, 0.0, "fallback", f"{miss}; falling back to {request.safest}"
    )


def settled(request: DecisionRequest) -> Decision:
    source = "guard" if request.guarded else "only-option"
    return Decision(request.options[0].identifier, 1.0, source, request.reason)


def legal_choice(answer: dict, identifiers: tuple[str, ...]) -> str | None:
    choice = answer.get("choice") if answer.get("type") == "choice" else None
    return choice if isinstance(choice, str) and choice in identifiers else None


def supported_confidence(request: DecisionRequest, answer: dict, choice: str) -> float:
    supports = (
        confidence_of(answer),
        confidence_against_safest(request, answer, choice),
    )
    return max((support for support in supports if support is not None), default=0.0)


def validated(request: DecisionRequest, replied: object) -> Decision:
    answer = named_answer(replied, request.decision)
    choice = legal_choice(answer, request.identifiers)
    if choice is None:
        return fallback(request, "the Decisions API named no legal option")
    stated = f"the Decisions API chose {choice} at confidence {confidence_of(answer)}"
    confidence = supported_confidence(request, answer, choice)
    if confidence < request.floor:
        return fallback(request, f"{stated}, below the floor of {request.floor}")
    return Decision(choice, confidence, "model", f"{request.reason}; {stated}")


def elapsed_milliseconds(started: float) -> int:
    return round((time.monotonic() - started) * 1000)


def decide(request: DecisionRequest, ask: Ask) -> Consultation:
    if len(request.options) == 1:
        return Consultation(settled(request), 0, 0, 0)
    started = time.monotonic()
    try:
        replied = ask(input_messages(request), questions(request))
    except ASK_ERRORS as error:
        miss = f"the Decisions API failed with {type(error).__name__}"
        return Consultation(
            fallback(request, miss), 1, elapsed_milliseconds(started), 0
        )
    return Consultation(
        validated(request, replied),
        1,
        elapsed_milliseconds(started),
        input_tokens(replied),
    )
