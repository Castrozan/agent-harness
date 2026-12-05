import importlib
import json
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as strategies

SCRIPTS_DIRECTORY = Path(__file__).resolve().parents[2] / "scripts"


@pytest.fixture(scope="module")
def grok_modules():
    with pytest.MonkeyPatch.context() as monkeypatch:
        monkeypatch.syspath_prepend(str(SCRIPTS_DIRECTORY))
        yield (
            importlib.import_module("grok_conversation"),
            importlib.import_module("grok_search"),
        )


@given(prompt=strategies.text())
def test_page_function_embeds_the_exact_request_body_for_any_prompt(
    grok_modules, prompt
):
    conversation, _ = grok_modules
    body = conversation.conversation_request_body(
        prompt, conversation.GROK_MODES["expert"]
    )
    function = conversation.conversation_page_function(body, 120)
    assert json.dumps(body, ensure_ascii=False) in function
    remainder = function.replace(json.dumps(body, ensure_ascii=False), "")
    assert "__BODY__" not in remainder
    assert "__ENDPOINT__" not in remainder
    assert "__TIMEOUT_MILLISECONDS__" not in remainder
    assert "120000" in remainder


def test_request_body_selects_the_mode_and_a_temporary_chat(grok_modules):
    conversation, _ = grok_modules
    body = conversation.conversation_request_body(
        "q", conversation.GROK_MODES["expert"]
    )
    assert (body["modelName"], body["modelMode"], body["temporary"]) == (
        "grok-4",
        "MODEL_MODE_EXPERT",
        True,
    )


class RecordingDevtools:
    def __init__(self, answer):
        self.answer = answer
        self.closed = []

    def connect(self):
        pass

    def open_background_page(self, url):
        return 42

    def evaluate(self, page_identifier, function):
        if isinstance(self.answer, Exception):
            raise self.answer
        return self.answer

    def close_page(self, page_identifier):
        self.closed.append(page_identifier)


def post(url):
    return {"url": url, "username": "u", "createTime": "t"}


def test_answer_deduplicates_searched_posts_and_closes_its_tab(grok_modules):
    conversation, search = grok_modules
    devtools = RecordingDevtools(
        {"message": "m", "xposts": [post("a"), post("b"), post("a")]}
    )
    answer = search.ask_grok("q", conversation.GROK_MODES["fast"], 10, devtools)
    assert [item["url"] for item in answer["xposts"]] == ["a", "b"]
    assert devtools.closed == [42]


@pytest.mark.parametrize(
    "answer",
    [{"error": "grok.com answered HTTP 429", "detail": "rate"}, RuntimeError("boom")],
)
def test_failed_request_still_closes_its_tab(grok_modules, answer):
    conversation, search = grok_modules
    devtools = RecordingDevtools(answer)
    with pytest.raises((conversation.GrokSearchError, RuntimeError)):
        search.ask_grok("q", conversation.GROK_MODES["fast"], 10, devtools)
    assert devtools.closed == [42]
