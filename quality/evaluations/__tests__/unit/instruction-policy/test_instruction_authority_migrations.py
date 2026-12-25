from instructions.instruction_surface_scanner import REPO_ROOT


INSTRUCTION_DIRECTORY = REPO_ROOT / "agent-harness/agent-instructions"
AGENT_HARNESS_SKILL_PATH = (
    INSTRUCTION_DIRECTORY / "skills" / "agent-workflows" / "agent-harness" / "SKILL.md"
)
CORE_COMPLEMENT_REQUIREMENTS = {
    INSTRUCTION_DIRECTORY
    / "core-rules"
    / "adaptive-implementation-delivery-process.md": ("#delegation)",),
    AGENT_HARNESS_SKILL_PATH: ("#evidence)", "#completion)", "#coding)"),
    INSTRUCTION_DIRECTORY / "skills" / "agent-workflows" / "deep-work" / "SKILL.md": (
        "#context)",
    ),
    INSTRUCTION_DIRECTORY / "skills" / "agent-workflows" / "deliver" / "SKILL.md": (
        "#evidence)",
        "#autonomy)",
        "#completion)",
        "#delegation)",
        "#context)",
        "#coding)",
    ),
    INSTRUCTION_DIRECTORY / "skills" / "development" / "explore" / "SKILL.md": (
        "#evidence)",
    ),
    INSTRUCTION_DIRECTORY / "interactive-communication.md": ("#evidence)",),
    INSTRUCTION_DIRECTORY / "skills" / "agent-workflows" / "orchestrate" / "SKILL.md": (
        "#delegation)",
        "#completion)",
    ),
    INSTRUCTION_DIRECTORY / "skills" / "knowledge" / "research" / "SKILL.md": (
        "#evidence)",
        "#autonomy)",
    ),
    INSTRUCTION_DIRECTORY / "skills/development/review/references/dotfiles-change.md": (
        "#evidence)",
        "#completion)",
        "#coding)",
    ),
    INSTRUCTION_DIRECTORY
    / "skills"
    / "agent-workflows"
    / "instructions"
    / "references"
    / "subagent-briefs.md": ("#delegation)",),
    INSTRUCTION_DIRECTORY / "skills/development/architecture/SKILL.md": ("#coding)",),
    INSTRUCTION_DIRECTORY / "skills/development/coding/SKILL.md": ("#coding)",),
    INSTRUCTION_DIRECTORY / "skills/development/coding/references/testing.md": (
        "#coding)",
    ),
    INSTRUCTION_DIRECTORY / "skills/services/nix/references/expert.md": ("#coding)",),
}


def test_every_migrated_complement_points_to_its_core_authority():
    missing_links = {
        str(path.relative_to(REPO_ROOT)): [
            authority
            for authority in authorities
            if authority not in path.read_text(encoding="utf-8")
        ]
        for path, authorities in CORE_COMPLEMENT_REQUIREMENTS.items()
        if any(
            authority not in path.read_text(encoding="utf-8")
            for authority in authorities
        )
    }

    assert not missing_links
