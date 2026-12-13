import importlib
import json
from pathlib import Path

import pytest

SCRIPTS_DIRECTORY = Path(__file__).resolve().parents[2] / "scripts"
CITED_TEXT = (
    "See https://x.com/alice/status/111 and https://twitter.com/bob/status/222, "
    "again https://x.com/alice/status/111?s=20 but not https://x.com/alice."
)
CITED_POSTS = [
    {"url": "https://x.com/alice/status/111", "username": "alice"},
    {"url": "https://x.com/bob/status/222", "username": "bob"},
]


@pytest.fixture(scope="module")
def grok_search():
    with pytest.MonkeyPatch.context() as monkeypatch:
        monkeypatch.syspath_prepend(str(SCRIPTS_DIRECTORY))
        yield importlib.import_module("grok_search")


@pytest.mark.parametrize(
    ("output", "expected_exit_code", "expected_posts"),
    [
        (
            "noise\n" + json.dumps({"type": "result", "text": CITED_TEXT}, indent=2),
            0,
            CITED_POSTS,
        ),
        ("", 1, None),
        (json.dumps({"type": "error", "message": "Not signed in. Run"}), 2, None),
        (json.dumps({"type": "result", "is_error": True}), 1, None),
    ],
)
def test_grok_run_becomes_cited_answer_or_the_exit_code_callers_branch_on(
    grok_search, monkeypatch, capsys, output, expected_exit_code, expected_posts
):
    commands = []

    def runner(command, timeout_seconds):
        commands.append(command)
        return output

    monkeypatch.setenv(grok_search.GROK_BINARY_VARIABLE, "/store/bin/grok")
    monkeypatch.setattr(grok_search, "run_grok", runner)
    exit_code = grok_search.main(["why", "--mode", "fast", "--deep", "--json"])
    captured = capsys.readouterr()
    assert exit_code == expected_exit_code
    command = commands[0]
    assert command[:3] == ["/store/bin/grok", "--single", "why"]
    assert command[command.index("--reasoning-effort") + 1] == "low"
    assert "Research in depth" in command[command.index("--rules") + 1]
    assert "--always-approve" not in command
    if expected_posts is None:
        assert captured.out == ""
        assert captured.err.startswith("grok-search: ")
        return
    assert json.loads(captured.out)["xposts"] == expected_posts
