import os

from codex_guard_test_support import (
    permission_decision_of,
    run_codex_pre_tool_use_dispatcher,
)


def test_the_kernel_judges_the_script_inside_a_codex_shell_command(tmp_path):
    script = "echo staging\ngit add -A"
    judged_script = tmp_path / "judged"
    kernel = tmp_path / "fleet-kernel-unwrapped"
    kernel.write_text(
        f'#!/bin/sh\ncat > "{judged_script}"\necho refused\nexit 1\n', encoding="utf-8"
    )
    kernel.chmod(0o755)

    result = run_codex_pre_tool_use_dispatcher(
        tmp_path,
        {"tool_name": "shell", "tool_input": {"command": ["bash", "-lc", script]}},
        {
            **os.environ,
            "HOME": str(tmp_path),
            "TMPDIR": str(tmp_path),
            "PATH": f"{tmp_path}{os.pathsep}{os.environ['PATH']}",
        },
    )

    assert permission_decision_of(result) == "deny"
    assert judged_script.read_text(encoding="utf-8") == script
