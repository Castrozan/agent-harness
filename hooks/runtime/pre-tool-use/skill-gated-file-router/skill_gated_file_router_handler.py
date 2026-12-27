from __future__ import annotations

import skill_loaded_marker
from changed_file_paths import collect_changed_file_paths
from file_path_components import path_components
from hook_dispatch import HandlerResult

DOCUMENTATION_FILENAME_ALWAYS_A_DOCUMENT = "readme.md"

DOCUMENTATION_DIRECTORY_PARTS = {"docs", "documentation"}

VENDORED_TREE_DIRECTORY_PARTS = {
    "node_modules",
    ".terraform",
    ".direnv",
    ".venv",
    "vendor",
}

DOCUMENTATION_AUTHORING_DIRECTIVE = (
    "BLOCKED: this file is user-facing documentation, so it must be authored against the "
    "documentation standards. This guard blocks every edit to a README or a file under a "
    "docs/ directory until you have loaded the humanize skill into context this session. "
    "Use Skill(skill='dotfiles:humanize') where supported; on Codex, run a standalone "
    "cat ~/.local/share/agent-plugins/dotfiles/plugin/skills/humanize/SKILL.md and read its complete output. "
    "Then re-attempt this edit applying those standards."
)


def is_documentation_file(file_path):
    path_parts = list(map(str.lower, path_components(file_path)))
    if not file_path.lower().endswith(".md"):
        return False
    if VENDORED_TREE_DIRECTORY_PARTS.intersection(path_parts):
        return False
    return (
        path_parts[-1] == DOCUMENTATION_FILENAME_ALWAYS_A_DOCUMENT
        or not DOCUMENTATION_DIRECTORY_PARTS.isdisjoint(path_parts)
    )


SKILL_GATES = (("humanize", is_documentation_file, DOCUMENTATION_AUTHORING_DIRECTIVE),)


def _requires_unloaded_skill(gate, edited_paths, session_id):
    skill_name, is_gated_file, _ = gate
    if not any(map(is_gated_file, edited_paths)):
        return False
    return not skill_loaded_marker.has_skill_loaded(skill_name, session_id)


def handle(hook_input):
    edited_paths = collect_changed_file_paths(hook_input)
    session_id = hook_input.get("session_id", "")
    for gate in SKILL_GATES:
        if _requires_unloaded_skill(gate, edited_paths, session_id):
            return HandlerResult(decision="deny", reason=gate[-1])
    return None
