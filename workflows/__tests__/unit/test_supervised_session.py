import argparse
import sys
from importlib import import_module
from pathlib import Path

from hypothesis import given
from hypothesis import strategies as st

sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[2] / "definitions/supervised-session/scripts"),
)
board_module = import_module("supervised_session.board")
card_module = import_module("supervised_session.card")
laps_module = import_module("supervised_session.laps")
planning_module = import_module("supervised_session.planning")
roles_module = import_module("supervised_session.roles")
cli_module = import_module("supervised_session.cli")

FILE_NAMES = ["a.py", "b.py", "c.py", "d.py", "e.py"]


def planned_task(identifier, files=(), depends_on=(), check="ruff check .", **extra):
    return {
        "id": identifier,
        "title": f"task {identifier}",
        "brief": "do it",
        "files": list(files),
        "check": check,
        "depends_on": list(depends_on),
    } | extra


def owner_question(text):
    return {
        "question": {
            "question": text,
            "options": ["x", "y"],
            "recommendation": "x",
            "why": "w",
        }
    }


def finish(board, task_id, passed=True):
    laps_module.record_work(
        board, task_id, {"status": "done", "summary": "s"}, passed, ""
    )


@st.composite
def generated_plans(draw):
    tasks = []
    for index in range(draw(st.integers(min_value=1, max_value=8))):
        earlier = [f"P{number}" for number in range(1, index + 1)]
        tasks.append(
            planned_task(
                f"P{index + 1}",
                files=draw(
                    st.lists(st.sampled_from(FILE_NAMES), max_size=3, unique=True)
                ),
                depends_on=draw(
                    st.lists(st.sampled_from(earlier), max_size=2, unique=True)
                )
                if earlier
                else [],
                check=draw(st.sampled_from(["", "ruff check .", "make test"])),
            )
        )
    return {"tasks": tasks, "decisions": [], "limits": []}


@given(generated_plans())
def test_lanes_never_share_a_file_or_run_ahead_of_a_dependency(plan):
    board = board_module.empty_board("goal")
    planning_module.merge_plan(board, plan)
    while (chosen := laps_module.pick(board))["mode"] == "work":
        lanes = [board_module.find_task(board, name) for name in chosen["lanes"]]
        assert 1 <= len(lanes) <= board_module.MAXIMUM_LANES
        claimed = [name for task in lanes for name in task["files"]]
        assert len(claimed) == len(set(claimed))
        finished = {
            task["id"] for task in board["tasks"] if task["state"] == board_module.DONE
        }
        assert all(set(task["depends_on"]) <= finished for task in lanes)
        for task in lanes:
            finish(board, task["id"])


def test_an_answer_in_the_inbox_releases_only_its_waiting_task():
    board = board_module.empty_board("goal")
    planning_module.merge_plan(
        board,
        {
            "tasks": [
                planned_task("P1", ["a.py"], **owner_question("first?")),
                planned_task("P2", ["b.py"], **owner_question("second?")),
            ]
        },
    )
    inbox = [{"kind": "answer", "question": "q1", "text": "take y", "at": 1.0}]
    laps_module.absorb_inbox(board, inbox)
    laps_module.absorb_inbox(board, inbox)
    answered = board_module.find_task(board, "T1")
    waiting = board_module.find_task(board, "T2")
    assert answered["state"] == board_module.READY
    assert answered["brief"].count("take y") == 1
    assert waiting["state"] == board_module.WAITING_OWNER
    assert "take y" not in waiting["brief"]
    assert laps_module.pick(board) == {"mode": "work", "lanes": ["T1"]}


def test_a_replan_drops_and_revises_without_touching_finished_work():
    board = board_module.empty_board("goal", "make test")
    planning_module.merge_plan(
        board,
        {
            "tasks": [
                planned_task("P1", ["a.py"]),
                planned_task("P2", ["b.py"], **owner_question("which?")),
                planned_task("P3", ["c.py"], check="ruff check c.py"),
            ],
            "decisions": [{"task": "P3", "decision": "kept it", "rule": "rule"}],
        },
    )
    finish(board, "T1")
    laps_module.absorb_inbox(
        board, [{"kind": "steer", "text": "go another way", "at": 1.0}]
    )
    assert laps_module.pick(board)["mode"] == "replan"
    finished_before = dict(board_module.find_task(board, "T1"))
    planning_module.apply_replan(
        board,
        {
            "drop": ["T1", "T2"],
            "revise": [{"id": "T3", "brief": "new brief", "check": "a; b"}],
        },
    )
    assert board_module.find_task(board, "T1") == finished_before
    assert board_module.find_task(board, "T2")["state"] == board_module.DROPPED
    assert board["questions"][0]["answer"] is not None
    revised = board_module.find_task(board, "T3")
    assert revised["brief"] == "new brief"
    assert revised["check"] == "make test"
    assert board["decisions"] == []
    assert board_module.pending_steering(board) == []
    assert laps_module.pick(board) == {"mode": "work", "lanes": ["T3"]}


def test_the_card_shows_what_needs_the_owner_and_the_final_check_verdict():
    board = board_module.empty_board("ship it")
    planning_module.merge_plan(
        board,
        {
            "tasks": [
                planned_task("P1", ["a.py"], check=""),
                planned_task("P2", ["b.py"], **owner_question("which?")),
            ]
        },
    )
    finish(board, "T1")
    run = {"elapsed": 65, "cost": 0.1, "error": ""}
    failed = {"phase": "done", "final_check": {"passed": False, "verdict": "1 failed"}}
    ungiven = {
        "phase": "done",
        "final_check": {"passed": None, "verdict": "no check given"},
    }
    card = card_module.render_card(board, failed, run, [], [])
    assert "NEEDS YOU" in card
    assert "Q1 (T2) which?" in card
    assert "options: x | y" in card
    assert "UNVERIFIED (no check): T1" in card
    assert "FINAL CHECK RED: 1 failed" in card
    assert "FINAL CHECK not run: no check given" in card_module.render_card(
        board, ungiven, run, [], []
    )

    assert "models:" not in card


ROLES = [
    {"role": "planner", "provider": "claude", "model": "sonnet", "effort": "medium"},
    {"role": "workers", "provider": "claude", "model": "sonnet", "effort": "low"},
]
MODELS_LINE = "models: planner claude/sonnet medium · workers claude/sonnet low"


def test_card_shows_models_line_after_goal_with_board():
    board = board_module.empty_board("ship it")
    lines = card_module.render_card(board, {"phase": "working"}, {}, [], ROLES).split(
        "\n"
    )
    assert lines[lines.index("goal: ship it") + 1] == MODELS_LINE


def test_card_shows_models_line_after_header_without_board():
    lines = card_module.render_card(None, {"phase": "planning"}, {}, [], ROLES).split(
        "\n"
    )
    assert lines[0].startswith("◆ SUPERVISED SESSION")
    assert lines[1:] == [MODELS_LINE]


def test_card_without_roles_has_no_models_line():
    card = card_module.render_card(None, {"phase": "planning"}, {}, [], [])
    assert "\n" not in card and "models:" not in card


@given(st.sampled_from(["", "small", "medium", "large"]))
def test_model_bindings_raise_only_tiers_below_the_floor(minimum_tier):
    tiers = roles_module.TIERS
    bindings = roles_module.model_bindings_for(minimum_tier)
    lower_tiers = set()
    for binding in bindings:
        lower, floor = binding.split("=")
        assert floor == minimum_tier
        assert tiers.index(lower) < tiers.index(floor)
        lower_tiers.add(lower)
    expected = set(tiers[: tiers.index(minimum_tier)]) if minimum_tier else set()
    assert lower_tiers == expected


def test_roles_from_trace_orders_resolved_roles():
    def resolution(model):
        return {"provider": "anthropic", "model": model, "effort": "high"}

    trace = [
        {"nodeId": "work_1", "resolution": resolution("worker-model")},
        {"nodeId": "check", "type": "bash"},
        {"nodeId": "replan", "resolution": resolution("replanner-model")},
        {"nodeId": "work_2", "skipped": True},
        {"nodeId": "plan", "resolution": resolution("planner-model")},
    ]
    assert roles_module.roles_from_trace(trace) == [
        {
            "role": "planner",
            "provider": "anthropic",
            "model": "planner-model",
            "effort": "high",
        },
        {
            "role": "replanner",
            "provider": "anthropic",
            "model": "replanner-model",
            "effort": "high",
        },
        {
            "role": "workers",
            "provider": "anthropic",
            "model": "worker-model",
            "effort": "high",
        },
    ]


def test_every_cli_command_and_option_has_help():
    parser = cli_module.build_parser()
    subparsers_action = next(
        action
        for action in parser._actions
        if isinstance(action, argparse._SubParsersAction)
    )
    assert all(choice.help for choice in subparsers_action._choices_actions)
    for command_parser in [parser, *subparsers_action.choices.values()]:
        for action in command_parser._actions:
            if isinstance(action, (argparse._HelpAction, argparse._SubParsersAction)):
                continue
            assert action.help, (command_parser.prog, action.dest)
