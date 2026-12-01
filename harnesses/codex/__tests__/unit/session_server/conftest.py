from unittest.mock import Mock

import pytest

import launch_private_session as launcher


@pytest.fixture
def private_launch(monkeypatch):
    monkeypatch.setenv("CODEX_LAUNCHER_BINARY", "/codex")
    monkeypatch.setenv("CODEX_THREAD_ID", "inherited-parent")
    monkeypatch.setenv("HERDR_PANE_ID", "own-pane")
    server = Mock(pid=456)
    server.poll.return_value = None
    client = Mock()
    client.wait.return_value = 7
    client.poll.return_value = 7
    processes = Mock(side_effect=[server, client])
    monkeypatch.setattr(launcher.subprocess, "Popen", processes)
    monkeypatch.setattr(launcher.threading, "Thread", Mock())
    ready = Mock()
    monkeypatch.setattr(launcher, "wait_for_session_server", ready)
    monkeypatch.setattr(launcher, "approve_private_launch_hooks", Mock())
    kill_group = Mock()
    monkeypatch.setattr(launcher.os, "killpg", kill_group)
    monkeypatch.setattr(launcher, "process_group_exists", lambda identifier: False)
    return server, client, processes, ready, kill_group
