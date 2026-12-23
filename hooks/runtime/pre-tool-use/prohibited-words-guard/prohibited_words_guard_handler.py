from __future__ import annotations

import os
import sys

_MODULE_DIRECTORY = os.path.dirname(os.path.realpath(__file__))
_ANCESTOR_DIRECTORY = _MODULE_DIRECTORY
_SHARED_MODULE_CANDIDATE_DIRECTORIES = [_MODULE_DIRECTORY]
while _ANCESTOR_DIRECTORY != os.path.dirname(_ANCESTOR_DIRECTORY):
    _ANCESTOR_DIRECTORY = os.path.dirname(_ANCESTOR_DIRECTORY)
    _SHARED_MODULE_CANDIDATE_DIRECTORIES.append(
        os.path.join(_ANCESTOR_DIRECTORY, "common")
    )
for _shared_module_candidate_directory in _SHARED_MODULE_CANDIDATE_DIRECTORIES:
    if (
        os.path.isdir(_shared_module_candidate_directory)
        and _shared_module_candidate_directory not in sys.path
    ):
        sys.path.insert(0, _shared_module_candidate_directory)

from changed_file_paths import collect_changed_file_paths  # noqa: E402
from hook_dispatch import HandlerResult  # noqa: E402
from personal_repository_commands import (  # noqa: E402
    command_skips_hooks_in_personal_repository,
    text_published_to_public_personal_repositories,
)
from personal_repository_policy import (  # noqa: E402
    find_prohibited_word,
    path_is_in_public_personal_repository,
    read_prohibited_words,
)
from prohibited_words_segments import collect_segments_to_inspect  # noqa: E402

SKIPPED_HOOKS_MESSAGE = (
    "BLOCKED (Bash): git hooks may not be skipped or redirected in a Castrozan "
    "repository. They keep client names and foreign identities out of public "
    "history. Fix what the hook reports instead."
)


def load_prohibited_words() -> list[str]:
    try:
        return read_prohibited_words()
    except OSError:
        return []


def load_machine_allowed_words() -> set[str]:
    raw_allowed_words = os.environ.get("PROHIBITED_WORDS_ALLOWED", "")
    return {
        entry.strip().lower() for entry in raw_allowed_words.split(",") if entry.strip()
    }


def find_prohibited_word_in_segments(
    prohibited_words: list[str], segments: list[tuple[str, str]]
):
    for label, text in segments:
        word = find_prohibited_word(prohibited_words, text)
        if word:
            return word, label
    return None


def _denial_for_violation(tool_name, violation):
    if violation is None:
        return None
    word, label = violation
    block_message = (
        f"BLOCKED ({tool_name}): the word '{word}' must not appear in {label} "
        f"outside private repositories. Move it into private-configuration, or remove it."
    )
    return _denial(block_message)


def _denial(block_message):
    return HandlerResult(
        decision="deny", reason=block_message, system_message=block_message
    )


def _find_word_reaching_public_personal_repository(
    prohibited_words, segments, hook_input
):
    if hook_input.get("tool_name") == "Bash":
        published_texts = text_published_to_public_personal_repositories(
            (hook_input.get("tool_input") or {}).get("command", "") or "",
            hook_input.get("cwd", "") or "",
        )
        return find_prohibited_word_in_segments(
            prohibited_words, [("published text", text) for text in published_texts]
        )
    violation = find_prohibited_word_in_segments(prohibited_words, segments)
    if violation and any(
        map(
            path_is_in_public_personal_repository,
            collect_changed_file_paths(hook_input),
        )
    ):
        return violation
    return None


def handle(hook_input):
    tool_name = hook_input.get("tool_name", "")
    tool_input = hook_input.get("tool_input", {}) or {}
    current_working_directory = hook_input.get("cwd", "") or ""

    if tool_name == "Bash" and command_skips_hooks_in_personal_repository(
        tool_input.get("command", "") or "", current_working_directory
    ):
        return _denial(SKIPPED_HOOKS_MESSAGE)

    prohibited_words = load_prohibited_words()
    if not prohibited_words:
        return None
    machine_allowed_words = load_machine_allowed_words()
    segments = collect_segments_to_inspect(
        tool_name, tool_input, current_working_directory
    )
    violation = find_prohibited_word_in_segments(
        [word for word in prohibited_words if word not in machine_allowed_words],
        segments,
    ) or _find_word_reaching_public_personal_repository(
        prohibited_words, segments, hook_input
    )
    return _denial_for_violation(tool_name, violation)
