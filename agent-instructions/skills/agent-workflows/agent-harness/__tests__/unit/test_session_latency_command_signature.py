from parsing.command_signature import command_signature

SIGNATURE_BY_COMMAND = {
    "cd /repo && git status": "git status",
    "cd /a; cd b && export X=1; nix build .#thing": "nix build",
    "FOO=1 BAR=2 make test": "make test",
    "timeout 30 nix flake check": "nix flake",
    "sudo -n systemctl restart foo": "systemctl restart",
    "git -C /some/repo log --oneline": "git log",
    "git -C": "git",
    "python3 -c 'print(1)'": "python3 -c",
    "python3 tool.py --flag": "python3 script",
    "for item in a b; do echo $item; done": "(shell-loop)",
    "ls -la | grep x": "ls",
    "/usr/bin/rg pattern": "rg",
    "git /an/absolute/path": "git",
    "echo 'unterminated": "echo",
    "FOO=1": "(empty)",
    "x" * 60: "x" * 40,
}


def test_command_signature_reduces_every_command_shape():
    observed = {command: command_signature(command) for command in SIGNATURE_BY_COMMAND}

    assert observed == SIGNATURE_BY_COMMAND
