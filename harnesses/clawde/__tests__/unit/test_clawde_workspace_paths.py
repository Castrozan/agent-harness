from pathlib import Path

import pytest

from clawde_workspace_paths import agents_directory


@pytest.fixture
def home_directory(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.delenv("CLAWDE_AGENTS_DIRECTORY", raising=False)
    return tmp_path


@pytest.mark.parametrize(
    ("configured_root", "expected_root"),
    [
        (None, "{home}/clawde"),
        ("", "{home}/clawde"),
        ("{home}/elsewhere/agents", "{home}/elsewhere/agents"),
        ("~/agents", "{home}/agents"),
        ("{home}/nested/../agents", "{home}/agents"),
    ],
)
def test_the_root_is_the_configured_one_resolved_else_clawde_under_the_home_directory(
    home_directory, monkeypatch, configured_root, expected_root
):
    if configured_root is not None:
        monkeypatch.setenv(
            "CLAWDE_AGENTS_DIRECTORY", configured_root.format(home=home_directory)
        )

    assert (
        agents_directory() == Path(expected_root.format(home=home_directory)).resolve()
    )
