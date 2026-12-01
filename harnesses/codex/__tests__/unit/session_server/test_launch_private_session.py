from pathlib import Path
import signal
import subprocess
from unittest.mock import Mock

import pytest

import launch_private_session as launcher


def test_private_launch_keeps_client_arguments_and_owns_server_lifetime(private_launch):
    server, client, processes, _, kill_group = private_launch
    original_launch = processes.side_effect

    def launch_process(command, **options):
        if "--remote" in command:
            launcher.approve_private_launch_hooks.assert_called_once()
        return next(original_launch)

    processes.side_effect = launch_process
    arguments = ["--sandbox", "danger-full-access", "resume", "--last"]
    assert launcher.run_private_session(arguments) == 7
    server_call, client_call = processes.call_args_list
    endpoint = server_call.args[0][-1]
    assert server_call.args[0] == ["/codex", "app-server", "--listen", endpoint]
    assert client_call.args[0] == ["/codex", "--remote", endpoint, *arguments]
    assert "start_new_session" not in client_call.kwargs
    environment = server_call.kwargs["env"]
    assert environment["HERDR_PANE_ID"] == "own-pane"
    assert "CODEX_THREAD_ID" not in environment
    socket_path = environment["CODEX_SESSION_SOCKET_PATH"]
    assert socket_path.startswith("/tmp/codex-session-")
    assert client_call.kwargs["env"] == environment
    assert not Path(socket_path).parent.exists()
    kill_group.assert_called_once_with(server.pid, signal.SIGTERM)
    client.terminate.assert_not_called()


def test_managed_permissions_apply_on_server_without_remote_resume_overrides(
    private_launch,
):
    _, _, processes, _, _ = private_launch
    launcher.run_private_session(
        [
            "--config",
            'default_permissions=":danger-full-access"',
            "--ask-for-approval",
            "never",
            "resume",
            "thread-123",
        ]
    )
    server_call, client_call = processes.call_args_list
    assert server_call.args[0][1:5] == [
        "-c",
        'default_permissions=":danger-full-access"',
        "-c",
        'approval_policy="never"',
    ]
    assert client_call.args[0][3:] == ["resume", "thread-123"]


def test_relative_codex_home_keeps_caller_location_when_server_changes_directory(
    private_launch, monkeypatch, tmp_path
):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("CODEX_HOME", "agent-home")
    _, _, processes, _, _ = private_launch
    launcher.run_private_session(["-C", str(tmp_path / "project")])
    server_call, client_call = processes.call_args_list
    assert server_call.kwargs["cwd"] == tmp_path / "project"
    expected_home = str(tmp_path / "agent-home")
    assert server_call.kwargs["env"]["CODEX_HOME"] == expected_home
    assert client_call.kwargs["env"]["CODEX_HOME"] == expected_home


def test_signal_exit_status_retains_native_signal(private_launch):
    _, client, _, _, _ = private_launch
    client.wait.return_value = -signal.SIGTERM
    assert launcher.run_private_session([]) == 143


def test_stuck_server_gets_bounded_shutdown_then_group_kill(monkeypatch):
    process = Mock(pid=789)
    process.wait.side_effect = [subprocess.TimeoutExpired("codex", 1), 0]
    kill_group = Mock()
    monkeypatch.setattr(launcher.os, "killpg", kill_group)
    monkeypatch.setattr(launcher, "process_group_exists", lambda identifier: False)
    launcher.stop_process(process, process_group=True)
    assert [call.args for call in kill_group.call_args_list] == [
        (789, signal.SIGTERM),
        (789, signal.SIGKILL),
    ]


def test_cleanup_kills_remaining_children_after_server_has_exited(monkeypatch):
    server = Mock(pid=789)
    server.wait.return_value = 0
    kill_group = Mock()
    monkeypatch.setattr(launcher.os, "killpg", kill_group)
    monkeypatch.setattr(launcher, "process_group_exists", lambda identifier: True)
    monkeypatch.setattr(launcher.time, "monotonic", Mock(side_effect=[0, 0, 2]))
    monkeypatch.setattr(launcher.time, "sleep", Mock())
    launcher.stop_process(server, process_group=True)
    assert [call.args for call in kill_group.call_args_list] == [
        (789, signal.SIGTERM),
        (789, signal.SIGKILL),
    ]


def test_server_failure_terminates_attached_client():
    server, client = Mock(), Mock()
    client.poll.return_value = None
    launcher.stop_client_when_server_exits(server, client)
    server.wait.assert_called_once_with()
    client.terminate.assert_called_once_with()


def test_launcher_keeps_ctrl_c_for_terminal_client_and_restores_handlers(monkeypatch):
    handlers = {}
    monkeypatch.setattr(launcher.signal, "getsignal", lambda number: "previous")
    monkeypatch.setattr(
        launcher.signal,
        "signal",
        lambda number, handler: handlers.update({number: handler}),
    )

    def run(arguments):
        assert handlers[signal.SIGINT] is launcher.keep_interrupt_with_terminal_client
        assert handlers[signal.SIGINT](signal.SIGINT, None) is None
        with pytest.raises(SystemExit) as stopped:
            handlers[signal.SIGTERM](signal.SIGTERM, None)
        assert stopped.value.code == 143
        return 0

    monkeypatch.setattr(launcher, "run_private_session", run)
    assert launcher.main() == 0
    assert set(handlers.values()) == {"previous"}
