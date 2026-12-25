import json
import os

import pytest

REFUSAL = "A law was broken.\nIt would run: anything"


@pytest.fixture
def judged_by_stub_kernel(tmp_path, monkeypatch, invoke_prohibited_command_guard_hook):
    def judge(exit_status):
        kernel = tmp_path / "fleet-kernel-unwrapped"
        kernel.write_text(
            "#!/bin/sh\n"
            f'printf "%s\\n" "$@" > "{tmp_path}/arguments"\n'
            f'cat > "{tmp_path}/judged"\n'
            f"printf '%s' '{REFUSAL}'\n"
            f"exit {exit_status}\n",
            encoding="utf-8",
        )
        kernel.chmod(0o755)
        monkeypatch.setenv("PATH", f"{tmp_path}{os.pathsep}{os.environ['PATH']}")
        payload = {
            "tool_name": "Bash",
            "tool_input": {"command": "echo hello"},
            "cwd": str(tmp_path),
        }
        result = invoke_prohibited_command_guard_hook(payload)
        assert result.returncode == 0
        return result.stdout

    return judge


def test_a_command_the_kernel_refuses_is_denied_with_its_reason(
    judged_by_stub_kernel, tmp_path
):
    answer = json.loads(judged_by_stub_kernel(exit_status=1))
    assert answer["hookSpecificOutput"]["permissionDecision"] == "deny"
    assert REFUSAL in answer["systemMessage"]
    assert (tmp_path / "judged").read_text(encoding="utf-8") == "echo hello"


@pytest.mark.parametrize("exit_status", [0, 101])
def test_only_a_refusal_stops_a_command(judged_by_stub_kernel, exit_status):
    assert REFUSAL not in judged_by_stub_kernel(exit_status)


def test_an_agent_denied_destruction_is_judged_without_it(
    judged_by_stub_kernel, tmp_path, monkeypatch
):
    declaration = tmp_path / "clawde" / "agents-denied-destructive-commands.json"
    declaration.parent.mkdir()
    declaration.write_text(json.dumps(["monster"]), encoding="utf-8")
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("CLAWDE_AGENT_NAME", "monster")
    judged_by_stub_kernel(exit_status=0)
    arguments = (tmp_path / "arguments").read_text(encoding="utf-8").splitlines()
    assert arguments == ["command", str(tmp_path), "--no-destruction"]
