from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class InstalledSkill:
    name: str
    tier: str
    instruction_characters: int


def skills_under(skills_directory: Path, tier: str) -> list[InstalledSkill]:
    if not skills_directory.is_dir():
        return []
    return [
        InstalledSkill(
            skill_file.parent.name, tier, len(skill_file.read_text(errors="replace"))
        )
        for skill_file in sorted(skills_directory.glob("*/SKILL.md"))
    ]


def installed_skills(plugin_root: Path) -> dict[str, InstalledSkill]:
    return {
        skill.name: skill
        for skills_directory, tier in (
            (plugin_root / "library" / "skills", "library"),
            (plugin_root / "skills", "top"),
        )
        for skill in skills_under(skills_directory, tier)
    }
