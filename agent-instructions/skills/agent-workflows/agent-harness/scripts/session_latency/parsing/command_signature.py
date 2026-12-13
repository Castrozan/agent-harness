import os
import re
import shlex

SUBCOMMAND_PROGRAMS = frozenset(
    {
        "git",
        "nix",
        "gh",
        "glab",
        "docker",
        "podman",
        "systemctl",
        "journalctl",
        "npm",
        "pnpm",
        "cargo",
        "go",
        "herdr",
        "orchestrator",
        "kubectl",
        "uv",
        "devenv",
        "a2a",
        "archon",
        "canon",
        "agent-evals",
        "dotfiles-evals",
        "dotfiles-session",
        "python3",
        "python",
        "node",
        "bun",
        "sqlite3",
        "tmux",
        "ssh",
        "agenix",
        "mvn",
        "gradle",
        "make",
    }
)
LAUNCH_WRAPPERS = frozenset(
    {
        "sudo",
        "timeout",
        "time",
        "env",
        "nice",
        "command",
        "exec",
        "stdbuf",
        "nohup",
        "xargs",
        "setsid",
    }
)
SCRIPT_INTERPRETERS = ("python3", "python", "node", "bun")
INLINE_CODE_FLAGS = ("-c", "-m", "-e", "-")
VALUE_OPTION_PROGRAMS = ("git", "gh", "glab")
VALUE_OPTIONS = ("-C", "-c", "--git-dir", "--work-tree", "-R", "-n", "--repo")
SHELL_CONSTRUCT_PROGRAMS = ("for", "while", "if", "until", "{", "(", "[", "[[", "case")
MAXIMUM_LEADING_STATEMENTS = 8
MAXIMUM_SUBCOMMAND_LENGTH = 30
MAXIMUM_PROGRAM_LENGTH = 40

ASSIGNED_VALUE = r"""(?:"[^"]*"|'[^']*'|\$\([^()]*\)|[^;&|\s])*"""
LEADING_STATEMENT_PATTERN = re.compile(
    r"^\s*(?:(?:cd|pushd|export|set|source|\.)\s[^;&|\n]*|[A-Za-z_][A-Za-z0-9_]*="
    + ASSIGNED_VALUE
    + r")\s*(?:&&|;|\n)\s*"
)
COMMAND_SEPARATOR_PATTERN = re.compile(r"\s*(?:&&|\|\||;|\||\n)\s*")
ENVIRONMENT_ASSIGNMENT_PATTERN = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
DURATION_ARGUMENT_PATTERN = re.compile(r"^\d+[smh]?$")


def command_signature(command: str) -> str:
    tokens = without_launch_prefix(tokenize(first_simple_command(command)))
    if not tokens:
        return "(empty)"
    return program_signature(os.path.basename(tokens[0]), tokens[1:])


def program_signature(program: str, arguments: list[str]) -> str:
    if program in SHELL_CONSTRUCT_PROGRAMS:
        return "(shell-loop)"
    signature = None
    if program in SUBCOMMAND_PROGRAMS:
        signature = subcommand_signature(program, arguments)
    return signature or program[:MAXIMUM_PROGRAM_LENGTH]


def first_simple_command(command: str) -> str:
    remaining = command.strip()
    for _ in range(MAXIMUM_LEADING_STATEMENTS):
        match = LEADING_STATEMENT_PATTERN.match(remaining)
        if not match:
            break
        remaining = remaining[match.end() :]
    return COMMAND_SEPARATOR_PATTERN.split(remaining, maxsplit=1)[0]


def tokenize(simple_command: str) -> list[str]:
    try:
        return shlex.split(simple_command)
    except ValueError:
        return simple_command.split()


def without_launch_prefix(tokens: list[str]) -> list[str]:
    index = 0
    while index < len(tokens) and is_launch_prefix(tokens[index]):
        index += 1
    return tokens[index:]


def is_launch_prefix(token: str) -> bool:
    return bool(
        ENVIRONMENT_ASSIGNMENT_PATTERN.match(token)
        or token in LAUNCH_WRAPPERS
        or token[:1] == "-"
        or DURATION_ARGUMENT_PATTERN.match(token)
    )


def subcommand_signature(program: str, arguments: list[str]) -> str | None:
    if program in SCRIPT_INTERPRETERS:
        return interpreter_signature(program, arguments)
    subcommand = first_positional_argument(program, arguments)
    if subcommand is None:
        return None
    return qualified_program(program, subcommand)


def qualified_program(program: str, subcommand: str) -> str:
    if "/" in subcommand or len(subcommand) >= MAXIMUM_SUBCOMMAND_LENGTH:
        return program
    return f"{program} {subcommand}"


def interpreter_signature(program: str, arguments: list[str]) -> str | None:
    if not arguments:
        return None
    if arguments[0] in INLINE_CODE_FLAGS:
        return f"{program} {arguments[0]}"
    return f"{program} script"


def first_positional_argument(program: str, arguments: list[str]) -> str | None:
    remaining = iter(arguments)
    for argument in remaining:
        if argument in VALUE_OPTIONS and program in VALUE_OPTION_PROGRAMS:
            next(remaining, None)
        elif not argument.startswith("-"):
            return argument
    return None
