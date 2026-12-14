import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

HOOK_LAUNCHER_TEMPLATE = Path(__file__).resolve().parents[3] / "run-hook.sh"

REPORT_BYTECODE_CACHE_SCOPE = """
import json, os, subprocess, sys
launched_command = subprocess.run(
    [sys.executable, "-c", "import os; print(os.environ.get('PYTHONPYCACHEPREFIX', ''))"],
    capture_output=True, text=True, check=True,
)
print(json.dumps({
    "hook_interpreter_cache": sys.pycache_prefix,
    "launched_command_cache_variable": launched_command.stdout.strip(),
}))
"""


@pytest.fixture
def bytecode_cache_scope(tmp_path):
    launcher = tmp_path / "run-hook.sh"
    launcher.write_text(
        HOOK_LAUNCHER_TEMPLATE.read_text(encoding="utf-8")
        .replace("@hookPythonInterpreter@", sys.executable)
        .replace("@wellputReplyHook@", "/wellput/hooks/reply_hook.py"),
        encoding="utf-8",
    )
    hook_script = tmp_path / "report.py"
    hook_script.write_text(REPORT_BYTECODE_CACHE_SCOPE, encoding="utf-8")
    cache_home = tmp_path / "cache"
    completed = subprocess.run(
        ["bash", str(launcher), str(hook_script)],
        capture_output=True,
        text=True,
        check=True,
        timeout=10,
        env={
            "PATH": os.environ["PATH"],
            "HOME": str(tmp_path),
            "XDG_CACHE_HOME": str(cache_home),
        },
    )
    return cache_home, json.loads(completed.stdout)


def test_the_hook_interpreter_caches_bytecode_under_the_hook_cache(
    bytecode_cache_scope,
):
    cache_home, scope = bytecode_cache_scope
    assert scope["hook_interpreter_cache"] == str(
        cache_home / "claude-code-hooks/pycache"
    )


def test_commands_a_hook_launches_keep_their_own_bytecode_cache(bytecode_cache_scope):
    _, scope = bytecode_cache_scope
    assert scope["launched_command_cache_variable"] == ""
