from pathlib import Path

import pytest

import dotfiles_workflow
from archon_runs import rendered_outcome
from dotfiles_workflow import (
    WorkflowCommand,
    build_launch_command,
    resolve_provider,
    resolve_workflow_command,
    workflow_inputs,
)

PROVIDER_CONFIGURATIONS = {
    "claude": "/store/archon-run-claude.yaml",
    "codex": "/store/archon-run-codex.yaml",
}
HOUSEKEEPING = WorkflowCommand(
    command_name="dotfiles-housekeeping",
    workflow_name="dotfiles-housekeeping",
    argument_names=("root", "subtree"),
    provider_configurations=PROVIDER_CONFIGURATIONS,
)


def test_the_packaged_environment_declares_the_command():
    command = resolve_workflow_command(
        {
            "DOTFILES_WORKFLOW_COMMAND": "dotfiles-housekeeping",
            "DOTFILES_WORKFLOW_NAME": "dotfiles-housekeeping",
            "DOTFILES_WORKFLOW_ARGUMENTS": "root subtree",
            "DOTFILES_WORKFLOW_PROVIDER_CONFIGURATIONS": (
                '{"claude": "/store/archon-run-claude.yaml"}'
            ),
        }
    )
    assert command.argument_names == ("root", "subtree")
    assert command.provider_configurations == {
        "claude": "/store/archon-run-claude.yaml"
    }


def test_running_the_script_directly_is_refused():
    with pytest.raises(SystemExit, match="packaged dotfiles-\\* command"):
        resolve_workflow_command({})


def provider_or_refusal(requested, environment):
    try:
        return resolve_provider(requested, environment, PROVIDER_CONFIGURATIONS)
    except SystemExit as refusal:
        return str(refusal)


@pytest.mark.parametrize(
    ("requested", "environment", "outcome"),
    [
        (None, {"CLAUDECODE": "1"}, "claude"),
        (None, {"CODEX_THREAD_ID": "01a1"}, "codex"),
        ("codex", {"CLAUDECODE": "1"}, "codex"),
        (
            None,
            {},
            "cannot tell which harness is calling: pass --provider claude|codex",
        ),
        (
            None,
            {"OPENCODE": "1"},
            "opencode cannot run dotfiles workflows yet: pass --provider claude|codex",
        ),
    ],
    ids=[
        "calling claude",
        "calling codex",
        "explicit provider wins",
        "unknown caller",
        "harness without a run configuration",
    ],
)
def test_the_provider_is_the_explicit_one_or_the_calling_harness_or_a_refusal(
    requested, environment, outcome
):
    assert provider_or_refusal(requested, environment) == outcome


def test_the_launch_runs_detached_in_place_with_the_provider_configuration():
    launch = build_launch_command(
        HOUSEKEEPING,
        "codex",
        ["--cwd", "/checkout"],
        {"root": "/checkout", "subtree": "agent-harness"},
    )
    assert launch[:4] == ["archon", "workflow", "run", "dotfiles-housekeeping"]
    assert launch[launch.index("--cwd") + 1] == "/checkout"
    assert launch[launch.index("--config") + 1] == "/store/archon-run-codex.yaml"
    assert {"--detach", "--json"} <= set(launch)
    assert "root=/checkout" in launch and "subtree=agent-harness" in launch


def test_empty_arguments_stay_out_of_the_inputs(monkeypatch):
    monkeypatch.setattr(dotfiles_workflow, "detect_calling_provider", lambda _: None)
    arguments = dotfiles_workflow.parse_run_command_line(
        HOUSEKEEPING, ["--subtree", "agent-harness"]
    )
    assert workflow_inputs(HOUSEKEEPING, Path("/checkout"), arguments) == {
        "root": "/checkout",
        "subtree": "agent-harness",
    }


@pytest.mark.parametrize(
    ("record", "printed"),
    [
        (
            {
                "status": "completed",
                "terminal_record": {"returns": {"value": {"page": "<main/>"}}},
            },
            'status=completed\n{\n  "page": "<main/>"\n}',
        ),
        (
            {
                "status": "failed",
                "terminal_record": {
                    "returns": None,
                    "error": "node slice failed",
                    "nodes": [
                        {
                            "node_id": "slice",
                            "state": "failed",
                            "error": "no such subtree",
                        },
                        {"node_id": "report", "state": "skipped"},
                    ],
                },
            },
            "status=failed\nnode slice failed\nno such subtree",
        ),
        (
            {"status": "running"},
            "status=running: still running; run dotfiles-workflow-wait run again",
        ),
    ],
    ids=["structured return as json", "failed run with its error", "running workflow"],
)
def test_a_run_prints_its_outcome(record, printed):
    assert rendered_outcome("run", record) == printed
