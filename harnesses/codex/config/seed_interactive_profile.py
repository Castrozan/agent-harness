from pathlib import Path
import sys
import tempfile
import tomllib

import tomli_w

from codex_runtime_configuration import merge_runtime_preserved_configuration


def seed_profile(profile_path: Path, instructions_path: Path) -> None:
    source_configuration = {
        "developer_instructions": instructions_path.read_text(encoding="utf-8")
    }
    try:
        current_configuration = tomllib.loads(profile_path.read_text())
    except FileNotFoundError:
        current_configuration = {}
    configuration = merge_runtime_preserved_configuration(
        source_configuration, current_configuration
    )
    _preserve_profile_model_settings(
        configuration, source_configuration, current_configuration
    )
    content = tomli_w.dumps(configuration).encode()
    if (
        not profile_path.is_symlink()
        and profile_path.exists()
        and profile_path.read_bytes() == content
    ):
        profile_path.chmod(0o600)
        return
    profile_path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=profile_path.parent, delete=False) as stream:
        temporary_path = Path(stream.name)
        try:
            stream.write(content)
            stream.flush()
            temporary_path.replace(profile_path)
        finally:
            temporary_path.unlink(missing_ok=True)


def _preserve_profile_model_settings(
    configuration: dict, source_configuration: dict, current_configuration: dict
) -> None:
    for setting in ("model", "model_reasoning_effort"):
        if setting in source_configuration:
            configuration[setting] = source_configuration[setting]
        elif setting in current_configuration:
            configuration[setting] = current_configuration[setting]


if __name__ == "__main__":
    seed_profile(*map(Path, sys.argv[1:]))
