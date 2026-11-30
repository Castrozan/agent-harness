import json
import subprocess

import pytest

import archon_runs
from archon_runs import answer_run, report_run, run_archon_json, wait_for_run

GATE = {
    "kind": "attention",
    "node": "confirm",
    "occurrence": "occurrence-1",
    "message": "Push the fix?",
    "options": [
        {"id": "merge", "label": "Commit and push", "does": "Pushes."},
        {"id": "escalate", "label": "Hold", "does": "Pushes nothing."},
    ],
    "recommendation": {"option": "merge", "why": "green", "confidence": "high"},
}


def archon_answering(monkeypatch, replies: dict) -> list[list[str]]:
    issued = []

    def answer(arguments, **_):
        issued.append(arguments[2:])
        reply = replies[arguments[2]]
        document = reply.pop(0) if isinstance(reply, list) else reply
        return completed_with(json.dumps(document))

    monkeypatch.setattr(subprocess, "run", answer)
    monkeypatch.setattr(archon_runs.time, "sleep", lambda _: None)
    return issued


def completed_with(stdout, stderr=""):
    return subprocess.CompletedProcess(["archon"], 0, stdout=stdout, stderr=stderr)


def test_a_json_reply_is_returned(monkeypatch):
    monkeypatch.setattr(
        subprocess,
        "run",
        lambda *_, **__: completed_with('{"ok": true, "runId": "r1"}'),
    )
    assert run_archon_json(["archon"])["runId"] == "r1"


def test_a_refused_request_surfaces_archon_error(monkeypatch):
    monkeypatch.setattr(
        subprocess,
        "run",
        lambda *_, **__: completed_with(
            '{"ok": false, "error": "No default provider"}'
        ),
    )
    with pytest.raises(SystemExit, match="No default provider"):
        run_archon_json(["archon"])


def test_non_json_output_surfaces_stderr(monkeypatch):
    monkeypatch.setattr(
        subprocess,
        "run",
        lambda *_, **__: completed_with("", "Error: Not in a git repository."),
    )
    with pytest.raises(SystemExit, match="Not in a git repository"):
        run_archon_json(["archon"])


def test_a_silent_archon_is_bounded(monkeypatch):
    def hang(*_, **keywords):
        raise subprocess.TimeoutExpired("archon", keywords["timeout"])

    monkeypatch.setattr(subprocess, "run", hang)
    with pytest.raises(SystemExit, match="no answer within 120 seconds"):
        run_archon_json(["archon"])


def test_a_wait_that_outlives_its_bound_still_reports(monkeypatch):
    def hang(*_, **keywords):
        raise subprocess.TimeoutExpired("archon", keywords["timeout"])

    monkeypatch.setattr(subprocess, "run", hang)
    assert wait_for_run("r1") is None


def test_a_report_waits_then_reads_the_run(monkeypatch):
    issued = []

    def answer(arguments, **_):
        issued.append(arguments[2])
        record = {
            "status": "completed",
            "terminal_record": {"returns": {"value": "done"}},
        }
        return completed_with(json.dumps(record))

    monkeypatch.setattr(subprocess, "run", answer)
    assert report_run("r1") == "status=completed\ndone"
    assert issued == ["wait", "get"]
    assert archon_runs.MAXIMUM_WAIT_SECONDS < 600


def test_a_paused_run_prints_its_gate_and_how_to_answer(monkeypatch):
    archon_answering(
        monkeypatch,
        {"wait": {}, "get": {"status": "paused"}, "attention": {"item": GATE}},
    )
    assert report_run("r1").splitlines() == [
        "status=paused: confirm waits for an answer",
        "Push the fix?",
        "  merge: Commit and push. Pushes.",
        "  escalate: Hold. Pushes nothing.",
        "Recommended: merge (high confidence): green",
        "Answer with: dotfiles-workflow-answer r1 <option>",
    ]


def test_an_answer_outside_the_gate_options_is_refused(monkeypatch):
    issued = archon_answering(monkeypatch, {"attention": {"item": GATE}})
    with pytest.raises(SystemExit, match="choose one of merge, escalate"):
        answer_run("r1", "approve")
    assert [arguments[0] for arguments in issued] == ["attention"]


def test_an_answer_resumes_the_run_and_reports_its_result(monkeypatch):
    finished = {
        "status": "completed",
        "terminal_record": {"returns": {"value": "pushed"}},
    }
    issued = archon_answering(
        monkeypatch,
        {
            "attention": {"item": GATE},
            "respond": {"ok": True},
            "get": [{"status": "paused"}, {"status": "running"}, finished],
            "wait": {},
        },
    )
    assert answer_run("r1", "merge") == "status=completed\npushed"
    assert issued[1][:5] == ["respond", "r1", "merge", "--occurrence", "occurrence-1"]
    assert [arguments[0] for arguments in issued].count("get") == 3


def test_an_answer_that_never_resumes_names_the_wait_command(monkeypatch):
    archon_answering(
        monkeypatch,
        {
            "attention": {"item": GATE},
            "respond": {"ok": True},
            "get": {"status": "paused"},
        },
    )
    with pytest.raises(SystemExit, match="did not resume within 30 seconds"):
        answer_run("r1", "merge")
