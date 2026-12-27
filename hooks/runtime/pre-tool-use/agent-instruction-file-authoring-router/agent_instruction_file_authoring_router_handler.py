from __future__ import annotations

import os

import skill_loaded_marker
from changed_file_paths import collect_changed_file_paths
from file_path_components import path_components
from hook_dispatch import HandlerResult

INSTRUCTION_FILENAMES_THAT_ARE_ALWAYS_AGENT_DIRECTED = {"claude.md", "agents.md"}

AGENT_DIRECTED_INSTRUCTION_RELATIVE_PATHS = {
    "agent-harness/agent-instructions/project-context/dotfiles-agent-instructions.md",
    "agent-harness/agent-instructions/core-rules/core.md",
    "agent-harness/agent-instructions/core-rules/core-skill-frontmatter.md",
}

AUTHORING_STANDARDS_DIRECTIVE = (
    "BLOCKED: this file instructs an AI agent, so it must be authored against the "
    "instruction-authoring standards. This guard blocks every edit to an AI instruction "
    "file until you have loaded the instructions skill into context this session. "
    "Use Skill(skill='dotfiles:instructions') where supported; on Codex, run a standalone "
    "cat ~/.local/share/agent-plugins/dotfiles/plugin/skills/instructions/SKILL.md and read its complete output. "
    "Also load the humanize skill with Skill(skill='dotfiles:humanize') or, on Codex, "
    "cat ~/.local/share/agent-plugins/dotfiles/plugin/skills/humanize/SKILL.md. Read any repo-local instruction-authoring "
    "guidance in the nearest CLAUDE.md or AGENTS.md, then re-attempt this edit "
    "applying those standards."
)


def has_loaded_instructions_skill_this_session(session_id):
    return skill_loaded_marker.has_skill_loaded("instructions", session_id)


def is_agent_directed_instruction_file(file_path):
    if not file_path:
        return False
    path_parts = path_components(file_path)
    file_name = os.path.basename(file_path).lower()
    if file_name in INSTRUCTION_FILENAMES_THAT_ARE_ALWAYS_AGENT_DIRECTED:
        return True
    if _matches_explicit_instruction_path(file_path):
        return True
    if os.path.splitext(file_path)[1].lower() != ".md":
        return False
    return any(part.lower() == "skills" for part in path_parts)


def _matches_explicit_instruction_path(file_path):
    return any(
        file_path == relative_path or file_path.endswith("/" + relative_path)
        for relative_path in AGENT_DIRECTED_INSTRUCTION_RELATIVE_PATHS
    )


def handle(hook_input):
    edited_paths = collect_changed_file_paths(hook_input)
    if not any(is_agent_directed_instruction_file(path) for path in edited_paths):
        return None

    if has_loaded_instructions_skill_this_session(hook_input.get("session_id", "")):
        return None

    return HandlerResult(decision="deny", reason=AUTHORING_STANDARDS_DIRECTIVE)
