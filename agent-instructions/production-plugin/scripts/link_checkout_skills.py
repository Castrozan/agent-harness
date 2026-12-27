import json
import shutil
import sys
from pathlib import Path


def replace_with_link(destination: Path, target: str) -> None:
    if destination.is_symlink():
        destination.unlink()
    elif destination.is_dir():
        shutil.rmtree(destination)
    destination.symlink_to(target)


def link_checkout_skills(bundle: Path, manifest: dict) -> None:
    plugin = bundle / "plugin"
    opencode = bundle / ".opencode"

    for skill_path, checkout_path in manifest["skills"].items():
        generated_skill = plugin / skill_path
        if not generated_skill.is_dir():
            raise ValueError(f"generated skill is missing: {skill_path}")
        replace_with_link(generated_skill, checkout_path)
        opencode_skill = opencode / "skills" / generated_skill.name
        if opencode_skill.exists():
            replace_with_link(opencode_skill, checkout_path)

    skill_parents = [plugin, plugin / "library", opencode]
    for skill_parent in skill_parents:
        for name, checkout_path in manifest["skillCategories"].items():
            replace_with_link(skill_parent / name, checkout_path)

    instruction_roots = [bundle, plugin.resolve().parent, plugin]
    for instruction_root in instruction_roots:
        for name, checkout_path in manifest["sharedInstructions"].items():
            replace_with_link(instruction_root / name, checkout_path)


def main() -> None:
    manifest_path, bundle_path = sys.argv[1:]
    link_checkout_skills(Path(bundle_path), json.loads(Path(manifest_path).read_text()))


if __name__ == "__main__":
    main()
