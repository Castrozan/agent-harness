from __future__ import annotations

import re
import shlex
from itertools import product
from pathlib import Path
from posixpath import join, normpath

READING_COMMANDS = {
    "awk",
    "bat",
    "cat",
    "glow",
    "gsed",
    "head",
    "less",
    "more",
    "nl",
    "sed",
    "tac",
    "tail",
}
COMMAND_PREFIXES = {
    "!",
    "builtin",
    "command",
    "do",
    "elif",
    "else",
    "env",
    "export",
    "if",
    "local",
    "nice",
    "nohup",
    "sudo",
    "then",
    "time",
    "until",
    "while",
    "{",
}
INSTALLED_SKILL_FILE = re.compile(
    r"/(?:\.(?:claude|codex|agents)/skills/dotfiles|agent-plugins/dotfiles|"
    r"\.(?:claude|codex)/plugins/cache/[^/]+/dotfiles|"
    r"[^/]*-agent-plugin-bundle/plugin)/(?:[^/]+/)*([^/*?\[$]+)/SKILL\.md$"
)
HEREDOC = re.compile(
    r"(?<!<)<<-?[ \t]*(['\"]?)(\w+)\1([^\n]*)\n(?:.*?\n)??[ \t]*\2[ \t]*(?=\n|\)|$)",
    re.DOTALL,
)
LINE_CONTINUATION = re.compile(r"\\\n")
ASSIGNMENT = re.compile(r"([A-Za-z_]\w*)=(.*)", re.DOTALL)
VARIABLE = re.compile(r"\$(?:\{(\w+)\}|(\w+))")
BRACES = re.compile(r"(?<!\$)\{([^{}]*,[^{}]*)\}")
IN_PLACE_EDIT = re.compile(r"-[A-Za-z]*i.*|--in-place.*")
SEPARATORS = ";&|()\n"
REDIRECTIONS = "<>"
MAXIMUM_EXPANSIONS = 200


def installed_skill_name(path: str) -> str | None:
    match = INSTALLED_SKILL_FILE.search(path)
    return match.group(1) if match else None


def shell_tokens(script: str) -> list[str]:
    lexer = shlex.shlex(
        script, posix=True, punctuation_chars=SEPARATORS + REDIRECTIONS
    )
    lexer.whitespace = " \t\r"
    lexer.whitespace_split = True
    lexer.commenters = ""
    return list(lexer)


def tokens_or_line_tokens(script: str) -> list[str]:
    try:
        return shell_tokens(script)
    except ValueError:
        tokens: list[str] = []
        for line in script.split("\n"):
            try:
                tokens += shell_tokens(line)
            except ValueError:
                tokens += line.replace(";", " ; ").replace("|", " | ").split()
            tokens.append("\n")
        return tokens


def simple_commands(command: str) -> list[list[str]]:
    script = LINE_CONTINUATION.sub(" ", HEREDOC.sub(r"\3", command))
    commands: list[list[str]] = [[]]
    skip_redirection_target = False
    for token in tokens_or_line_tokens(script):
        if token and set(token) <= set(SEPARATORS + REDIRECTIONS):
            skip_redirection_target = ">" in token and "(" not in token
            if set(token) & set("()") or not set(token) & set(REDIRECTIONS):
                commands.append([])
        elif skip_redirection_target:
            skip_redirection_target = False
        else:
            commands[-1].append(token)
    return [words for words in commands if words]


def brace_expansions(word: str) -> list[str]:
    match = BRACES.search(word)
    if not match:
        return [word]
    return [
        expansion
        for choice in match.group(1).split(",")
        for expansion in brace_expansions(
            word[: match.start()] + choice + word[match.end() :]
        )
    ][:MAXIMUM_EXPANSIONS]


def expansions(word: str, variables: dict[str, list[str]]) -> list[str]:
    names = list(
        dict.fromkeys(
            name
            for match in VARIABLE.finditer(word)
            if (name := match.group(1) or match.group(2)) in variables
        )
    )
    expanded = []
    for values in product(*(variables[name] for name in names)):
        chosen = dict(zip(names, values, strict=True))
        expanded += brace_expansions(
            VARIABLE.sub(
                lambda match: chosen.get(
                    match.group(1) or match.group(2), match.group(0)
                ),
                word,
            )
        )
        if len(expanded) >= MAXIMUM_EXPANSIONS:
            break
    return expanded


def absolute_path(path: str, directory: str) -> str:
    if path == "~" or path.startswith("~/"):
        path = str(Path.home()) + path[1:]
    return normpath(join(directory, path))


def without_prefixes(
    words: list[str], variables: dict[str, list[str]]
) -> list[str]:
    for position, word in enumerate(words):
        assignment = ASSIGNMENT.fullmatch(word)
        if assignment:
            name, value = assignment.groups()
            variables[name] = expansions(value, variables)
        elif word not in COMMAND_PREFIXES:
            return words[position:]
    return []


def skills_read_by_command(command: str, directory: str) -> list[str]:
    variables = {"HOME": [str(Path.home())]}
    skills: dict[str, None] = {}
    for words in simple_commands(command):
        words = without_prefixes(words, variables)
        if not words:
            continue
        program, arguments = words[0].rsplit("/", 1)[-1], words[1:]
        if program == "for" and arguments[1:2] == ["in"]:
            variables[arguments[0]] = [
                value
                for word in arguments[2:]
                for value in expansions(word, variables)
            ]
        elif program in {"cd", "pushd"} and arguments:
            destinations = expansions(arguments[-1], variables)
            if destinations:
                directory = absolute_path(destinations[0], directory)
        elif program in READING_COMMANDS and not (
            program in {"sed", "gsed"}
            and any(IN_PLACE_EDIT.fullmatch(word) for word in arguments)
        ):
            for word in arguments:
                for path in expansions(word, variables):
                    skill = installed_skill_name(absolute_path(path, directory))
                    if skill:
                        skills[skill] = None
    return list(skills)
