import json
import re

import pytest
from claude_pxpipe_harness import (
    FAILING_PROXY_SOURCE,
    SILENT_PROXY_SOURCE,
    claude_record,
    launcher_environment,
    process_is_alive,
    proxy_environment_record,
    proxy_process_id,
    records_directory,
    run_launcher,
    state_root,
)

LOOPBACK_ADDRESS = re.compile(r"http://127\.0\.0\.1:(\d+)")


def test_arguments_and_exit_code_pass_through_to_claude(tmp_path):
    environment = launcher_environment(tmp_path, FAKE_CLAUDE_EXIT_CODE="7")

    result = run_launcher(environment, ["-p", "hello world", "--verbose"])

    assert result.returncode == 7
    record = claude_record(tmp_path)
    assert record["arguments"][-3:] == ["-p", "hello world", "--verbose"]


def test_claude_reaches_the_private_proxy_on_a_loopback_port(tmp_path):
    run_launcher(launcher_environment(tmp_path))

    record = claude_record(tmp_path)
    assert LOOPBACK_ADDRESS.fullmatch(record["base_url"])
    assert record["proxy_reachable"] is True


def test_the_proxy_is_gone_after_claude_exits(tmp_path):
    run_launcher(launcher_environment(tmp_path))

    assert not process_is_alive(proxy_process_id(tmp_path))


def test_the_proxy_gets_exactly_the_tested_environment(tmp_path):
    environment = launcher_environment(
        tmp_path, ANTHROPIC_UPSTREAM="https://upstream.invalid"
    )

    run_launcher(environment)

    proxy_environment = proxy_environment_record(tmp_path)
    port = LOOPBACK_ADDRESS.fullmatch(claude_record(tmp_path)["base_url"]).group(1)
    assert proxy_environment["PORT"] == port
    assert proxy_environment["HOST"] == "127.0.0.1"
    assert proxy_environment["PXPIPE_MODELS"] == "claude-opus-5-6"
    assert proxy_environment["PXPIPE_SESSION_STATE"] == "off"
    assert json.loads(proxy_environment["PXPIPE_GPT_PROFILES"]) == {
        "claude-opus-5-6": {
            "stripCols": 260,
            "style": {"cellWBonus": 1, "cellHBonus": 4},
            "historyStyle": {},
        }
    }
    assert "ANTHROPIC_BASE_URL" not in proxy_environment
    assert "ANTHROPIC_UPSTREAM" not in proxy_environment
    [launch_directory] = state_root(tmp_path).iterdir()
    assert proxy_environment["PXPIPE_LOG"].startswith(str(launch_directory))
    assert proxy_environment["PXPIPE_CONFIG"].startswith(str(launch_directory))
    assert (launch_directory / "server.log").exists()


def test_a_proxy_that_never_listens_is_an_error_and_claude_never_starts(tmp_path):
    environment = launcher_environment(
        tmp_path,
        SILENT_PROXY_SOURCE,
        CLAUDE_PXPIPE_PROXY_STARTUP_TIMEOUT_SECONDS="1",
    )

    result = run_launcher(environment)

    assert result.returncode == 1
    assert "did not accept connections" in result.stderr
    assert str(state_root(tmp_path)) in result.stderr
    assert "server.log" in result.stderr
    assert not (records_directory(tmp_path) / "claude.json").exists()
    assert not process_is_alive(proxy_process_id(tmp_path))


def test_a_proxy_that_exits_early_is_an_error_and_claude_never_starts(tmp_path):
    result = run_launcher(launcher_environment(tmp_path, FAILING_PROXY_SOURCE))

    assert result.returncode == 1
    assert "exited with code 3" in result.stderr
    assert "server.log" in result.stderr
    assert not (records_directory(tmp_path) / "claude.json").exists()


def test_an_already_set_base_address_is_refused_before_anything_starts(tmp_path):
    environment = launcher_environment(tmp_path)
    environment["ANTHROPIC_BASE_URL"] = "http://127.0.0.1:9"

    result = run_launcher(environment)

    assert result.returncode == 2
    assert "ANTHROPIC_BASE_URL is already set" in result.stderr
    assert not (records_directory(tmp_path) / "claude.json").exists()
    assert not (records_directory(tmp_path) / "proxy.pid").exists()
    assert not state_root(tmp_path).exists()


@pytest.mark.parametrize(
    ("arguments", "expected_arguments"),
    [
        ([], ["--model", "claude-opus-5-6"]),
        (["-p", "hi"], ["--model", "claude-opus-5-6", "-p", "hi"]),
        (["--model", "other", "-p", "hi"], ["--model", "other", "-p", "hi"]),
        (["--model=other"], ["--model=other"]),
    ],
)
def test_the_model_default_is_added_only_when_the_user_gives_none(
    tmp_path, arguments, expected_arguments
):
    run_launcher(launcher_environment(tmp_path), arguments)

    assert claude_record(tmp_path)["arguments"] == expected_arguments
