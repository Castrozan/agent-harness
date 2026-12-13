import importlib
import json
from datetime import date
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
def grok_modules():
    with pytest.MonkeyPatch.context() as monkeypatch:
        monkeypatch.syspath_prepend(str(SCRIPTS_DIRECTORY))
        yield (
            importlib.import_module("grok_search"),
            importlib.import_module("x_digest"),
        )


@pytest.mark.parametrize(
    ("output", "expected_exit_code", "expected_posts"),
    [
        (
            "noise\n" + json.dumps({"type": "result", "text": CITED_TEXT}),
            0,
            CITED_POSTS,
        ),
        ("", 1, None),
        ("not json", 1, None),
        (json.dumps({"type": "error", "message": "Not signed in. Run"}), 2, None),
        (json.dumps({"type": "error", "message": "rate limited"}), 1, None),
        (json.dumps({"type": "result", "is_error": True}), 1, None),
    ],
)
def test_grok_run_becomes_cited_answer_or_the_exit_code_callers_branch_on(
    grok_modules, monkeypatch, capsys, output, expected_exit_code, expected_posts
):
    grok_search, _ = grok_modules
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


def test_each_digest_topic_is_written_once_a_day_and_failures_are_reported(
    grok_modules, tmp_path
):
    grok_search, x_digest = grok_modules
    (tmp_path / "X digest done (2026-03-02).md").write_text("earlier")

    def ask(prompt, mode, deep, timeout_seconds):
        if "broken" in prompt:
            raise grok_search.GrokSearchError("Not signed in", 2)
        return {"message": " found ", "xposts": CITED_POSTS[:1]}

    run = x_digest.DigestRun(tmp_path, True, 60, date(2026, 3, 2))
    report = x_digest.write_digests(["done", "a/b", "broken"], run, ask=ask)
    assert report == {
        "written": ["X digest a b (2026-03-02).md"],
        "skipped": ["X digest done (2026-03-02).md"],
        "failed": [{"topic": "broken", "error": "Not signed in"}],
        "directory": str(tmp_path),
    }
    assert (tmp_path / "X digest done (2026-03-02).md").read_text() == "earlier"
    assert (tmp_path / report["written"][0]).read_text() == (
        "[[ReadItLater]] [[X Digest]]\n\n# X digest: a/b (2026-03-02)\n\nfound\n\n"
        "## Posts cited\n\n- https://x.com/alice/status/111\n"
    )
