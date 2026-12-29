from __future__ import annotations

OPENING_PROMPT_WORDS_BY_PROGRAM = {
    "claude": ("--",),
    "codex": ("--",),
    "grok": ("--",),
    "opencode": ("--prompt",),
    "pi": (),
}


def _is_owned_by(resume_record: dict, caller_lineage: set[int]) -> bool:
    owner = resume_record.get("owner")
    return isinstance(owner, dict) and owner.get("pid") in caller_lineage


def _is_restorable(resume_record: dict) -> bool:
    if not resume_record.get("chosen") or not resume_record.get("trusted"):
        return False
    command = resume_record.get("command")
    return isinstance(command, list) and bool(command)


def restorable_resume_record(
    resume_records: list[dict], caller_lineage: set[int]
) -> dict | None:
    for resume_record in resume_records:
        if _is_owned_by(resume_record, caller_lineage) and _is_restorable(
            resume_record
        ):
            return resume_record
    return None


def resume_command_opening_with(resume_record: dict, prompt: str) -> list[str] | None:
    opening_prompt_words = OPENING_PROMPT_WORDS_BY_PROGRAM.get(
        resume_record.get("program")
    )
    if opening_prompt_words is None:
        return None
    return [
        *(str(word) for word in resume_record["command"]),
        *opening_prompt_words,
        prompt,
    ]
