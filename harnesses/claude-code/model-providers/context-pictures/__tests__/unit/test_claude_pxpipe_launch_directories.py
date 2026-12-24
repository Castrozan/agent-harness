import os
import sys

from claude_pxpipe_harness import SCRIPTS_DIRECTORY

sys.path.insert(0, str(SCRIPTS_DIRECTORY))
from pxpipe_proxy import launch_directories as LAUNCH_DIRECTORIES


PROCESS_ID_ABOVE_EVERY_SYSTEM_LIMIT = 99999999


def test_only_the_ten_newest_launch_directories_remain(tmp_path):
    previous_names = [
        f"20200101T0000{index:02d}-{PROCESS_ID_ABOVE_EVERY_SYSTEM_LIMIT}"
        for index in range(12)
    ]
    for name in previous_names:
        (tmp_path / name).mkdir()

    launch_directory = LAUNCH_DIRECTORIES.create_launch_directory(tmp_path)

    remaining = sorted(entry.name for entry in tmp_path.iterdir())
    assert len(remaining) == 10
    assert launch_directory.name in remaining
    assert remaining[:-1] == previous_names[3:]


def test_an_old_launch_that_still_runs_keeps_its_directory(tmp_path):
    running_launch = tmp_path / f"20190101T000000-{os.getpid()}"
    running_launch.mkdir()
    for index in range(12):
        (
            tmp_path / f"20200101T0000{index:02d}-{PROCESS_ID_ABOVE_EVERY_SYSTEM_LIMIT}"
        ).mkdir()

    LAUNCH_DIRECTORIES.create_launch_directory(tmp_path)

    assert running_launch.is_dir()


def test_the_state_root_follows_the_state_home_variable(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path))

    assert LAUNCH_DIRECTORIES.state_root_directory() == tmp_path / "claude-pxpipe"


def test_the_state_root_falls_back_to_the_home_state_directory(tmp_path, monkeypatch):
    monkeypatch.delenv("XDG_STATE_HOME", raising=False)
    monkeypatch.setenv("HOME", str(tmp_path))

    assert (
        LAUNCH_DIRECTORIES.state_root_directory()
        == tmp_path / ".local" / "state" / "claude-pxpipe"
    )
