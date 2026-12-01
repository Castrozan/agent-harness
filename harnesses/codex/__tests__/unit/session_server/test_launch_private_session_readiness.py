from pathlib import Path
import signal
from types import SimpleNamespace
from unittest.mock import Mock, call

import pytest

import launch_private_session as launcher
import native_codex_fallback
import session_server_readiness


@pytest.mark.parametrize("failure_stage", ["readiness", "approval"])
def test_failed_startup_never_opens_client_and_reaps_server(
    private_launch, failure_stage
):
    server, _, processes, ready, kill_group = private_launch
    if failure_stage == "readiness":
        ready.side_effect = RuntimeError("not ready")
    else:
        launcher.approve_private_launch_hooks.side_effect = RuntimeError("not ready")
    with pytest.raises(RuntimeError, match="not ready"):
        launcher.run_private_session([])
    assert processes.call_count == 1
    kill_group.assert_called_once_with(server.pid, signal.SIGTERM)
    server.wait.assert_called_once_with(timeout=1.0)


def test_readiness_timeout_tears_down_server_then_runs_native_codex(
    private_launch, monkeypatch, tmp_path
):
    server, _, processes, _, kill_group = private_launch
    clock = SimpleNamespace(monotonic=Mock(side_effect=[0, 4.99, 5]), sleep=Mock())
    monkeypatch.setattr(session_server_readiness, "time", clock)
    monkeypatch.setattr(
        launcher,
        "wait_for_session_server",
        session_server_readiness.wait_for_session_server,
    )
    openlog = Mock()
    syslog_record = Mock()
    monkeypatch.setattr(native_codex_fallback.syslog, "openlog", openlog)
    monkeypatch.setattr(native_codex_fallback.syslog, "syslog", syslog_record)
    arguments = ["--sandbox", "danger-full-access", "resume", "--last"]
    monkeypatch.setenv(
        "CODEX_SESSION_SOCKET_PATH", str(tmp_path / "inherited-codex.sock")
    )

    def exec_native(binary, command, environment):
        socket_path = Path(
            processes.call_args.kwargs["env"]["CODEX_SESSION_SOCKET_PATH"]
        )
        assert not socket_path.parent.exists()
        assert kill_group.call_args_list == [call(server.pid, signal.SIGTERM)]
        assert binary == "/codex"
        assert command == [binary, "--no-daemon", *arguments]
        assert "CODEX_SESSION_SOCKET_PATH" not in environment
        assert "CODEX_THREAD_ID" not in environment
        assert environment["HERDR_PANE_ID"] == "own-pane"
        openlog.assert_called_once_with("codex-private-session")
        assert syslog_record.call_args.args[0] == native_codex_fallback.syslog.LOG_ERR
        assert "private_server_readiness_timeout" in syslog_record.call_args.args[1]
        syslog_record.assert_called_once()
        raise SystemExit(5)

    monkeypatch.setattr(native_codex_fallback.os, "execve", exec_native)
    with pytest.raises(SystemExit) as exited:
        launcher.run_private_session(arguments)
    assert exited.value.code == 5
    assert processes.call_count == 1
    clock.sleep.assert_called_once_with(0.05)


def test_readiness_rejects_a_dead_server(tmp_path):
    server = Mock()
    server.poll.return_value = 1
    with pytest.raises(RuntimeError, match="exited during startup"):
        launcher.wait_for_session_server(server, tmp_path / "server.sock")
