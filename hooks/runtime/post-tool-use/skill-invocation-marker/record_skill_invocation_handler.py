from __future__ import annotations

import skill_loaded_marker


def invoked_skill_name(tool_input):
    return (tool_input.get("skill", "") or "").strip().lower()


def canonical_skill_name(skill_name):
    return skill_name.rsplit(":", 1)[-1].strip()


def handle(hook_input: dict):
    tool_input = hook_input.get("tool_input", {})
    skill_name = invoked_skill_name(tool_input)
    if not skill_name:
        return None
    skill_loaded_marker.record_skill_loaded(
        canonical_skill_name(skill_name), hook_input.get("session_id", "")
    )
    return None
