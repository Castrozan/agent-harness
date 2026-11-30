import json
import subprocess


import archon_answers
from archon_answers import answer_run
from archon_runs import report_run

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
    monkeypatch.setattr(archon_answers.time, "sleep", lambda _: None)
    return issued


def completed_with(stdout):
    return subprocess.CompletedProcess(["archon"], 0, stdout=stdout, stderr="")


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
    assert [arguments[0] for arguments in issued][-2:] == ["wait", "get"]
