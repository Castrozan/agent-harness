import os
import subprocess
import sys
import termios
from unittest.mock import Mock

import pytest

import steward_terminal_space


@pytest.mark.parametrize("rows, expected_rows", [(2, 8), (8, 8), (38, 38)])
def test_launch_guard_restores_real_terminal_size(rows, expected_rows):
    terminal_master, terminal_slave = os.openpty()
    try:
        termios.tcsetwinsize(terminal_slave, (rows, 132))

        subprocess.run(
            [sys.executable, steward_terminal_space.__file__],
            stdout=terminal_slave,
            stderr=subprocess.PIPE,
            check=True,
            timeout=5,
        )

        assert termios.tcgetwinsize(terminal_slave) == (expected_rows, 132)
    finally:
        os.close(terminal_master)
        os.close(terminal_slave)


@pytest.mark.parametrize(
    "columns, rows, resized",
    [
        (132, 8, False),
        (132, 38, False),
        (132, 2, True),
        (80, 0, True),
        (24, 7, True),
    ],
)
def test_only_a_collapsed_terminal_is_resized_and_only_its_inherited_terminal(
    monkeypatch, columns, rows, resized
):
    monkeypatch.setattr(
        os, "get_terminal_size", lambda: os.terminal_size((columns, rows))
    )
    resize = Mock()
    monkeypatch.setattr(termios, "tcsetwinsize", resize)

    steward_terminal_space.ensure_terminal_space()

    if resized:
        resize.assert_called_once_with(1, (8, columns))
    else:
        resize.assert_not_called()


@pytest.mark.parametrize(
    "terminal_size, resize_failure, message",
    [
        (Mock(side_effect=OSError("no terminal")), None, "no terminal"),
        (lambda: os.terminal_size((132, 2)), OSError("resize denied"), "resize denied"),
    ],
)
def test_a_missing_terminal_or_a_failed_resize_prevents_launch(
    monkeypatch, terminal_size, resize_failure, message
):
    monkeypatch.setattr(os, "get_terminal_size", terminal_size)
    resize = Mock(side_effect=resize_failure)
    monkeypatch.setattr(termios, "tcsetwinsize", resize)

    with pytest.raises(OSError, match=message):
        steward_terminal_space.ensure_terminal_space()

    assert resize.call_count == (resize_failure is not None)
