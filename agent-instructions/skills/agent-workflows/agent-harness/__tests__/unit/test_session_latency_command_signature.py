import pytest
from parsing.command_signature import command_signature


@pytest.mark.parametrize(
    ("command", "expected"),
    [
        ("cd /repo && git status", "git status"),
        ("cd /a; cd b && export X=1; nix build .#thing", "nix build"),
        ("FOO=1 BAR=2 make test", "make test"),
        ("timeout 30 nix flake check", "nix flake"),
        ("sudo -n systemctl restart foo", "systemctl restart"),
        ("git -C /some/repo log --oneline", "git log"),
        ("git -C", "git"),
        ("python3 -c 'print(1)'", "python3 -c"),
        ("python3 tool.py --flag", "python3 script"),
        ("python3", "python3"),
        ("for item in a b; do echo $item; done", "(shell-loop)"),
        ("ls -la | grep x", "ls"),
        ("/usr/bin/rg pattern", "rg"),
        ("git /an/absolute/path", "git"),
        ("echo 'unterminated", "echo"),
        ("", "(empty)"),
        ("FOO=1", "(empty)"),
    ],
)
def test_command_signature_reduces_command_to_program_shape(command, expected):
    assert command_signature(command) == expected


def test_command_signature_truncates_long_program_names():
    assert command_signature("x" * 60) == "x" * 40
