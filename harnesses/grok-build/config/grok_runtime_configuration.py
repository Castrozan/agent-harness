from __future__ import annotations

runtime_preserved_section_names = (
    "marketplace",
    "models",
    "ui",
    "memory",
    "experiments",
)


def merge_runtime_preserved_configuration(
    nix_source: dict, current_config: dict
) -> dict:
    merged_config = dict(nix_source)
    for section_name in runtime_preserved_section_names:
        _preserve_runtime_section(
            merged_config, current_config, nix_source, section_name
        )
    return merged_config


def _preserve_runtime_section(
    merged_config: dict, current_config: dict, nix_source: dict, section_name: str
) -> None:
    current_section = current_config.get(section_name)
    source_section = nix_source.get(section_name)
    if not isinstance(current_section, dict):
        return
    if isinstance(source_section, dict):
        merged_config[section_name] = current_section | source_section
    elif section_name not in nix_source:
        merged_config[section_name] = current_section
