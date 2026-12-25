import json
from pathlib import Path
import subprocess
import sys
from unittest.mock import Mock

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "forge" / "scripts"))

from ci_watcher import watcher as ci_watcher
from forge.repository import Repository


@pytest.fixture
def github_run(monkeypatch, tmp_path):
    result = {
        "databaseId": 42,
        "attempt": 2,
        "headSha": "a" * 40,
        "status": "completed",
        "conclusion": "success",
        "url": "https://github.com/owner/repository/actions/runs/42",
        "jobs": [{"name": "first"}, {"name": "second"}],
    }
    process = Mock()
    process.wait.return_value = 0
    calls = []

    def start(command, **options):
        calls.append(command)
        options["stdout"].write("native watcher progress\n")
        return process

    def finish(command, **options):
        calls.append(command)
        if "--json" in command:
            return subprocess.CompletedProcess(command, 0, json.dumps(result))
        options["stdout"].write("first job evidence\nsecond job evidence\n")
        return subprocess.CompletedProcess(command, 0)

    monkeypatch.setattr(ci_watcher.tempfile, "mkdtemp", lambda **options: str(tmp_path))
    monkeypatch.setattr(
        ci_watcher,
        "resolve_repository",
        lambda **options: Repository("github", "github.com", "owner/repository"),
    )
    monkeypatch.setattr(ci_watcher, "slower_than_usual", lambda *arguments: [])
    monkeypatch.setattr(ci_watcher.subprocess, "Popen", start)
    monkeypatch.setattr(ci_watcher.subprocess, "run", finish)
    return result, process, calls
