import io
import json
import sys

import fix_loop_requests


def test_a_loop_that_escalated_asks_for_a_hold_without_a_review(
    tmp_path, monkeypatch, capsys
):
    (tmp_path / "task.txt").write_text("add(2, 2) returns 5")
    outcome = {"loop": {"choice": "escalate"}, "review": None}
    monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps(outcome)))
    monkeypatch.setattr(
        sys, "argv", ["fix-loop-requests", "merge", "--artifacts", str(tmp_path)]
    )
    fix_loop_requests.main()
    request = json.loads(capsys.readouterr().out)
    assert [option["id"] for option in request["options"]] == ["escalate"]
    assert "No review ran" in request["evidence"]
