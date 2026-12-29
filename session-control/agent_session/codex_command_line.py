from __future__ import annotations

CODEX_OPTIONS_WITH_VALUES = frozenset(
    {
        "-a",
        "--add-dir",
        "--ask-for-approval",
        "-c",
        "--cd",
        "--config",
        "--disable",
        "--enable",
        "-i",
        "--image",
        "--local-provider",
        "-m",
        "--model",
        "-p",
        "--profile",
        "--remote",
        "--remote-auth-token-env",
        "-s",
        "--sandbox",
        "-C",
    }
)


def codex_resume_arguments(words: list[str]) -> list[str] | None:
    word_index = _codex_resume_word_index(words)
    if word_index is None:
        return None
    return words[word_index + 1 :]


def _scan_codex_resume_argument(words, word_index):
    word = words[word_index]
    if word == "resume":
        return True, word_index
    if word == "--":
        return None
    if word in CODEX_OPTIONS_WITH_VALUES:
        return False, word_index + 2
    if word.startswith("-"):
        return False, word_index + 1
    return None


def _codex_resume_word_index(words):
    word_index = 1
    while word_index < len(words):
        scan_result = _scan_codex_resume_argument(words, word_index)
        if scan_result is None:
            return None
        is_resume_command, next_index = scan_result
        if is_resume_command:
            return next_index
        word_index = next_index
    return None


def _is_codex_image_option(word):
    return (
        word == "--image"
        or word.startswith("--image=")
        or word == "-i"
        or (word.startswith("-i") and len(word) > 2)
    )


def _first_codex_positional_argument(resume_arguments):
    skip_next_word = False
    for word in resume_arguments:
        if skip_next_word:
            skip_next_word = False
            continue
        if word in CODEX_OPTIONS_WITH_VALUES:
            skip_next_word = True
            continue
        if word.startswith("-"):
            continue
        return word
    return None


def codex_session_identifier_from_command_words(words: list[str]) -> str | None:
    resume_arguments = codex_resume_arguments(words)
    if resume_arguments is None or "--last" in resume_arguments:
        return None
    if any(_is_codex_image_option(word) for word in resume_arguments):
        return None
    return _first_codex_positional_argument(resume_arguments)
