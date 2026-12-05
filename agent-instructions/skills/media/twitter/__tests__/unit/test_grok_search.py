import importlib
from pathlib import Path

import pytest

SCRIPTS_DIRECTORY = Path(__file__).resolve().parents[2] / "scripts"


@pytest.fixture(scope="module")
def grok_modules():
    with pytest.MonkeyPatch.context() as monkeypatch:
        monkeypatch.syspath_prepend(str(SCRIPTS_DIRECTORY))
        yield (
            importlib.import_module("grok_conversation"),
            importlib.import_module("grok_search"),
            importlib.import_module("grok_chrome_devtools"),
        )


class RecordingDevtools:
    def __init__(self, answer, close_failure=None):
        self.answer = answer
        self.close_failure = close_failure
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
        if self.close_failure:
            raise self.close_failure


def post(url):
    return {"url": url, "username": "u", "createTime": "t"}


@pytest.mark.parametrize(
    ("answer", "close_fails", "expected_urls"),
    [
        (
            {"message": "m", "xposts": [post("a"), post("b"), post("a")]},
            False,
            ["a", "b"],
        ),
        ({"message": "m", "xposts": [post("a")]}, True, ["a"]),
        ({"error": "grok.com answered HTTP 429", "detail": "rate"}, False, None),
        (RuntimeError("boom"), False, None),
    ],
)
def test_ask_grok_always_closes_its_tab_and_keeps_finished_answers(
    grok_modules, answer, close_fails, expected_urls
):
    conversation, search, _ = grok_modules
    close_failure = (
        conversation.GrokSearchError("close failed") if close_fails else None
    )
    devtools = RecordingDevtools(answer, close_failure)
    if expected_urls is None:
        with pytest.raises((conversation.GrokSearchError, RuntimeError)):
            search.ask_grok("q", conversation.GROK_MODES["fast"], 10, devtools)
    else:
        result = search.ask_grok("q", conversation.GROK_MODES["fast"], 10, devtools)
        assert [item["url"] for item in result["xposts"]] == expected_urls
    assert devtools.closed == [42]


@pytest.mark.parametrize(
    ("output", "is_error"),
    [
        ("Error: No page found\n", True),
        ('[{"type":"text","text":"Error: Navigation timeout"}]', True),
        ("warning preamble\nError: Could not connect to Chrome\n", True),
        ('{"pages":[{"id":3,"url":"https://a.test/","title":"Error: 502"}]}', False),
        ("Script ran on page. Output saved to /tmp/result.json.", False),
    ],
)
def test_only_lines_the_tool_starts_with_error_count_as_failures(
    grok_modules, output, is_error
):
    _, _, devtools = grok_modules
    assert devtools.reports_error(output) is is_error
