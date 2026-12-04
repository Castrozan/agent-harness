import json
import sys
from importlib import import_module
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[3] / "definitions/supervised-session/scripts"),
)
transcript_rows = import_module("transcript_rows")
board_module = import_module("supervised_session.board")
card_module = import_module("supervised_session.card")
check_logs_module = import_module("supervised_session.check_logs")
inspection_module = import_module("supervised_session.observation.inspection")
nodes_module = import_module("supervised_session.nodes")
observed_module = import_module("supervised_session.observation.observed")
planning_module = import_module("supervised_session.planning")

START = transcript_rows.START
row = transcript_rows.row
tool_call = transcript_rows.tool_call
twice_run_worker_rows = transcript_rows.twice_run_worker_rows


def observation_for(tmp_path, rows, board=None, lanes=(), now=60):
    return observed_module.Observation(
        state_directory=tmp_path,
        record={"root": str(tmp_path), "baseline_commit": ""},
        board=board,
        phase={"lanes": list(lanes)},
        run={"run_id": "r1", "status": "running", "first_launched_at": START},
        rows=rows,
        lanes=list(lanes),
        now=START + now,
        owner_alive=True,
    )


def board_with_one_working_task(check="true"):
    board = board_module.empty_board("goal")
    planned = {
        "id": "P1",
        "title": "first",
        "brief": "do it",
        "files": ["a.py"],
        "check": check,
        "depends_on": [],
    }
    planning_module.merge_plan(board, {"tasks": [planned]})
    board_module.find_task(board, "T1")["state"] = board_module.WORKING
    return board


def test_a_subject_resolves_to_a_task_then_a_step_and_names_what_exists(tmp_path):
    observation = observation_for(
        tmp_path, twice_run_worker_rows(), board_with_one_working_task(), ["T1"]
    )
    task_view = inspection_module.inspect(observation, "t1", 5)
    assert task_view.startswith("◆ TASK T1 first")
    assert "◆ STEP work_1 ⟳" in task_view
    step_view = inspection_module.inspect(observation, "laps.work_1", 5)
    assert step_view.startswith("◆ STEP work_1 ⟳")
    assert "open: Bash command=pytest -q" in step_view
    assert "old.py" not in step_view
    with pytest.raises(board_module.BoardError, match="tasks: T1; steps: work_1"):
        inspection_module.inspect(observation, "nope", 5)


def test_the_overview_shows_planner_events_until_a_board_exists(tmp_path):
    rows = [row(0, "node_start", "plan"), tool_call(1, "plan", "a", pattern="x")]
    overview = inspection_module.inspect(observation_for(tmp_path, rows), "", 5)
    assert "no board yet: the planner is still working" in overview
    assert "Read pattern=x" in overview
    assert "spend not reported yet" in overview


def test_check_lap_keeps_each_task_check_output_for_inspection(tmp_path):
    board_module.save_board(tmp_path, board_with_one_working_task("echo checked"))
    (tmp_path / "lanes.json").write_text(json.dumps(["T1"]))
    result = nodes_module.check_lap(tmp_path, tmp_path, ['{"status": "done"}'])
    assert result == {"passed": 1, "failed": 0}
    log = check_logs_module.read_check_log(tmp_path, "T1").splitlines()
    assert log[0] == "attempt 1 passed: echo checked"
    assert "checked" in log[1:]


def test_the_card_shows_what_a_working_lane_is_doing(tmp_path):
    observation = observation_for(
        tmp_path,
        twice_run_worker_rows(),
        board_with_one_working_task(),
        ["T1"],
        now=250,
    )
    card = card_module.render_card(
        card_module.CardInputs(
            observation.board,
            observation.phase,
            {"elapsed": 250, "status": "running"},
            [],
            [],
            observed_module.running_activity_lines(observation),
        )
    )
    assert "⟳ T1 first: in lane work_1 ⟳ 2 tool calls" in card
    assert "QUIET 3m20s" in card
