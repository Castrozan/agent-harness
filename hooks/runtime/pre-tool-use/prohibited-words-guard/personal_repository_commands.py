from __future__ import annotations

import itertools
import os
import re
from collections.abc import Iterator
from typing import NamedTuple

from personal_repository_policy import (
    is_public_personal_remote,
    path_is_in_personal_repository,
    path_is_in_public_personal_repository,
)
from shell_simple_commands import simple_commands_in

_COMMAND_WRAPPERS = {"command", "env", "exec", "nohup", "rtk", "sudo", "time"}
_ENVIRONMENT_ASSIGNMENT_PATTERN = re.compile(r"[A-Za-z_]\w*=")
_HOOK_PATH_ASSIGNMENT_PATTERN = re.compile(
    r"(?:--config-env=)?core\.hookspath(?:=| +[^\s)])", re.IGNORECASE
)
_COMMIT_SHORT_NO_VERIFY_PATTERN = re.compile(r"-[aeiopqsvz]*n")
_READ_ONLY_CONFIG_ARGUMENTS = {"get", "list", "--get", "--get-all", "--list", "-l"}
_GH_PUBLISHING_GROUPS = {"gist", "issue", "pr", "release", "repo"}
_GH_PUBLISHING_ACTIONS = {"comment", "create", "edit", "merge", "review"}
_GH_TEXT_FILE_OPTIONS = ("--body-file", "--notes-file", "-F")
_GH_REPOSITORY_OPTIONS = ("--repo", "-R")


class ProgramInvocation(NamedTuple):
    program: str
    arguments: list[str]
    directory: str


def _without_wrappers(words: list[str]) -> list[str]:
    for index, word in enumerate(words):
        if word in _COMMAND_WRAPPERS or _ENVIRONMENT_ASSIGNMENT_PATTERN.match(word):
            continue
        return words[index:]
    return []


def _program_invocations(command: str, directory: str) -> Iterator[ProgramInvocation]:
    for simple_command in simple_commands_in(command):
        words = _without_wrappers(simple_command)
        if not words:
            continue
        program = os.path.basename(words[0])
        if program == "cd" and len(words) > 1:
            directory = os.path.join(directory, os.path.expanduser(words[-1]))
            continue
        yield ProgramInvocation(program, words[1:], directory)


def _option_values(arguments: list[str], options: tuple[str, ...]) -> list[str]:
    values = [
        value
        for option, value in zip(arguments, arguments[1:], strict=False)
        if option in options
    ]
    values += [
        argument.partition("=")[2]
        for argument in arguments
        if argument.startswith(tuple(f"{option}=" for option in options))
    ]
    return values


def _git_directory(invocation: ProgramInvocation) -> str:
    directory = invocation.directory
    for requested_directory in _option_values(invocation.arguments, ("-C",)):
        candidate = os.path.join(directory, os.path.expanduser(requested_directory))
        if os.path.isdir(candidate):
            directory = candidate
    return directory


def _redirects_hooks(arguments: list[str]) -> bool:
    assignment_candidates = [
        " ".join(neighbours) for neighbours in itertools.pairwise([*arguments, ""])
    ]
    return _READ_ONLY_CONFIG_ARGUMENTS.isdisjoint(arguments) and any(
        map(_HOOK_PATH_ASSIGNMENT_PATTERN.match, assignment_candidates)
    )


def _skips_verification(arguments: list[str]) -> bool:
    return "--no-verify" in arguments or (
        "commit" in arguments
        and any(map(_COMMIT_SHORT_NO_VERIFY_PATTERN.match, arguments))
    )


def command_skips_hooks_in_personal_repository(command: str, directory: str) -> bool:
    return any(
        invocation.program == "git"
        and (
            _redirects_hooks(invocation.arguments)
            or _skips_verification(invocation.arguments)
        )
        and path_is_in_personal_repository(_git_directory(invocation))
        for invocation in _program_invocations(command, directory)
    )


def _publishes_through_gh(invocation: ProgramInvocation) -> bool:
    return (
        invocation.program == "gh"
        and not _GH_PUBLISHING_GROUPS.isdisjoint(invocation.arguments[:3])
        and not _GH_PUBLISHING_ACTIONS.isdisjoint(invocation.arguments)
    )


def _gh_targets_public_personal_repository(invocation: ProgramInvocation) -> bool:
    if "gist" in invocation.arguments[:3]:
        return True
    repositories = _option_values(invocation.arguments, _GH_REPOSITORY_OPTIONS)
    if repositories:
        return is_public_personal_remote(f"/{repositories[-1]}")
    return path_is_in_public_personal_repository(invocation.directory)


def _published_file_text(invocation: ProgramInvocation) -> list[str]:
    texts = []
    for text_file in _option_values(invocation.arguments, _GH_TEXT_FILE_OPTIONS):
        path = os.path.join(invocation.directory, os.path.expanduser(text_file))
        try:
            with open(path, encoding="utf-8", errors="replace") as text_file_handle:
                texts.append(text_file_handle.read())
        except OSError:
            continue
    return texts


def text_published_to_public_personal_repositories(
    command: str, directory: str
) -> list[str]:
    texts = []
    for invocation in _program_invocations(command, directory):
        if _publishes_through_gh(invocation) and _gh_targets_public_personal_repository(
            invocation
        ):
            texts.append(" ".join(invocation.arguments))
            texts.extend(_published_file_text(invocation))
    return texts
