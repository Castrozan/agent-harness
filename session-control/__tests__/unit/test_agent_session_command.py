import json
import os
from functools import reduce

import pytest

from agent_session_command_runner import (
    CONTINUATION_PROMPT,
    SESSION_IDENTIFIER,
    agent_response,
    pane_manager_calls,
    run_command,
)
from agent_session_rex_fixture import (
    REX_BLOCK_IDENTIFIER,
    UNRELATED_PROCESS_IDENTIFIER,
    rex_codex_resume_record,
    rex_environment,
    rex_resume_record,
)

OTHER_SESSION_IDENTIFIER = "01a0840b-752f-7d60-b58d-7fe21ffa3761"
REX_ENCLOSING_PANE_CHECK = f"block call -b {REX_BLOCK_IDENTIFIER} process"
READ_ONLY_CALL_PREFIXES = ("agent get", "block call")


@pytest.mark.parametrize(
    ("agent_name", "session_identifier"),
    [("codex", SESSION_IDENTIFIER), ("claude", "claude-session")],
)
def test_restart_delegates_self_lifecycle_to_herdr(
    tmp_path, agent_name, session_identifier
):
    result = run_command(
        tmp_path,
        ["restart"],
        {"HERDR_AGENT_RESPONSE": agent_response(agent_name, session_identifier)},
    )

    assert result.returncode == 0
    assert result.stdout.splitlines() == [
        "agent",
        "restart",
        "--prompt",
        CONTINUATION_PROMPT,
    ]
    assert pane_manager_calls(tmp_path) == [
        "agent get w1:p2",
        f"agent restart --prompt {CONTINUATION_PROMPT}",
    ]


@pytest.mark.parametrize(
    ("environment", "persist_session", "refusal"),
    [
        pytest.param({}, False, "has no saved rollout", id="herdr-unsaved-codex"),
        pytest.param(
            {"CODEX_THREAD_ID": OTHER_SESSION_IDENTIFIER},
            True,
            "Herdr targets",
            id="herdr-other-codex-session",
        ),
        pytest.param(
            rex_environment(resume_records=[]),
            True,
            "no trusted resume command",
            id="rex-without-resume-record",
        ),
        pytest.param(
            rex_environment(resume_records=[rex_resume_record(trusted=False)]),
            True,
            "no trusted resume command",
            id="rex-untrusted-resume-record",
        ),
        pytest.param(
            rex_environment(resume_records=[rex_resume_record("vim", ["vim", "-S"])]),
            True,
            "cannot open vim with the continuation prompt",
            id="rex-program-without-opening-prompt",
        ),
        pytest.param(
            rex_environment(resume_records=[rex_codex_resume_record()]),
            False,
            "has no saved rollout",
            id="rex-unsaved-codex",
        ),
        pytest.param(
            {
                **rex_environment(resume_records=[rex_codex_resume_record()]),
                "CODEX_THREAD_ID": OTHER_SESSION_IDENTIFIER,
            },
            True,
            "Rex targets",
            id="rex-other-codex-session",
        ),
    ],
)
def test_restart_refuses_before_touching_the_pane(
    tmp_path, environment, persist_session, refusal
):
    result = run_command(
        tmp_path, ["restart"], environment, persist_session=persist_session
    )

    assert result.returncode == 1
    assert refusal in result.stderr
    assert all(
        call.startswith(READ_ONLY_CALL_PREFIXES)
        for call in pane_manager_calls(tmp_path)
    )


@pytest.mark.parametrize(
    ("environment", "expected_calls"),
    [
        pytest.param({}, ["agent exit"], id="herdr"),
        pytest.param(
            {"REX_BLOCK": REX_BLOCK_IDENTIFIER},
            ["agent exit"],
            id="herdr-inside-rex",
        ),
        pytest.param(
            rex_environment(),
            [REX_ENCLOSING_PANE_CHECK, f"block close {REX_BLOCK_IDENTIFIER}"],
            id="rex",
        ),
    ],
)
def test_exit_closes_the_enclosing_pane(tmp_path, environment, expected_calls):
    result = run_command(tmp_path, ["exit"], environment)

    assert result.returncode == 0
    assert pane_manager_calls(tmp_path) == expected_calls


@pytest.mark.parametrize(
    ("environment", "target_key_path", "expected_value"),
    [
        pytest.param({}, ("result", "agent", "agent"), "codex", id="herdr"),
        pytest.param(
            rex_environment(), ("process", "child", "pid"), os.getpid(), id="rex"
        ),
    ],
)
def test_print_target_resolves_the_callers_pane(
    tmp_path, environment, target_key_path, expected_value
):
    result = run_command(tmp_path, ["exit", "--print-target"], environment)

    assert result.returncode == 0
    target = json.loads(result.stdout)
    assert reduce(lambda value, key: value[key], target_key_path, target) == (
        expected_value
    )


@pytest.mark.parametrize("operation", ["restart", "exit"])
@pytest.mark.parametrize("environment", [{}, rex_environment()], ids=["herdr", "rex"])
def test_clawde_owned_sessions_refuse_direct_lifecycle(
    tmp_path, operation, environment
):
    result = run_command(
        tmp_path,
        [operation],
        {**environment, "CLAWDE_AGENT_NAME": "steward"},
    )

    assert result.returncode == 1
    assert "Clawde-managed" in result.stderr
    assert result.stdout == ""
    assert pane_manager_calls(tmp_path) == []


@pytest.mark.parametrize("operation", ["restart", "compact", "exit"])
def test_every_operation_requires_an_enclosing_pane(tmp_path, operation):
    result = run_command(tmp_path, [operation], {"HERDR_PANE_ID": ""})

    assert result.returncode == 1
    assert "No enclosing Herdr or Rex pane" in result.stderr
    assert result.stdout == ""


@pytest.mark.parametrize(
    "arguments", [["restart"], ["compact"], ["exit"], ["exit", "--print-target"]]
)
def test_rex_operations_refuse_a_block_that_does_not_enclose_the_caller(
    tmp_path, arguments
):
    result = run_command(
        tmp_path,
        arguments,
        rex_environment(block_child_process_identifier=UNRELATED_PROCESS_IDENTIFIER),
    )

    assert result.returncode == 1
    assert "does not enclose this process" in result.stderr
    assert result.stdout == ""
    assert pane_manager_calls(tmp_path) == [REX_ENCLOSING_PANE_CHECK]
