import os
import signal
import subprocess

import pytest
from claude_pxpipe_harness import (
    launcher_environment,
    process_is_alive,
    proxy_process_id,
    records_directory,
    start_launcher,
    wait_until,
)


def start_launcher_holding_claude(tmp_path):
    release_file = tmp_path / "release"
    environment = launcher_environment(
        tmp_path, FAKE_CLAUDE_RELEASE_FILE=str(release_file)
    )
    launcher = start_launcher(environment)
    wait_until(lambda: (records_directory(tmp_path) / "claude.json").exists())
    return launcher, release_file


def test_the_proxy_runs_in_its_own_session(tmp_path):
    launcher, release_file = start_launcher_holding_claude(tmp_path)
    try:
        proxy_id = proxy_process_id(tmp_path)

        assert os.getsid(proxy_id) == proxy_id
        assert os.getsid(proxy_id) != os.getsid(launcher.pid)
    finally:
        release_file.write_text("")
        launcher.wait(timeout=20)


def test_an_interrupt_stays_with_claude_and_leaves_the_proxy_running(tmp_path):
    launcher, release_file = start_launcher_holding_claude(tmp_path)
    proxy_id = proxy_process_id(tmp_path)

    launcher.send_signal(signal.SIGINT)
    with pytest.raises(subprocess.TimeoutExpired):
        launcher.wait(timeout=1)

    assert launcher.poll() is None
    assert process_is_alive(proxy_id)
    release_file.write_text("")
    assert launcher.wait(timeout=20) == 0
    assert not process_is_alive(proxy_id)


@pytest.mark.parametrize("received_signal", [signal.SIGTERM, signal.SIGHUP])
def test_a_termination_signal_ends_claude_and_stops_the_proxy(
    tmp_path, received_signal
):
    launcher, _release_file = start_launcher_holding_claude(tmp_path)
    proxy_id = proxy_process_id(tmp_path)

    launcher.send_signal(received_signal)

    assert launcher.wait(timeout=20) == 128 + received_signal
    assert not process_is_alive(proxy_id)
