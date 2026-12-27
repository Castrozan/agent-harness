from __future__ import annotations

import contextlib
import os
import pathlib
import sys
import tempfile
import tomllib

import tomli_w

sys.path.append(str(pathlib.Path(__file__).resolve().parent.parent / "config"))

from grok_runtime_configuration import merge_runtime_preserved_configuration


def share_main_home(main_home: pathlib.Path, scoped_home: pathlib.Path) -> None:
    for entry in main_home.iterdir():
        if entry.is_dir() or entry.name == "AGENTS.md":
            with contextlib.suppress(FileExistsError):
                (scoped_home / entry.name).symlink_to(entry)


def read_configuration(configuration_path: pathlib.Path) -> dict:
    try:
        return tomllib.loads(configuration_path.read_text("utf-8"))
    except (FileNotFoundError, tomllib.TOMLDecodeError):
        return {}


def write_configuration_with_every_tool(
    main_home: pathlib.Path, scoped_home: pathlib.Path
) -> None:
    main_configuration = tomllib.loads((main_home / "config.toml").read_text("utf-8"))
    for section_name in ("plugins", "skills"):
        main_configuration.get(section_name, {}).pop("disabled", None)
    scoped_configuration_path = scoped_home / "config.toml"
    configuration = merge_runtime_preserved_configuration(
        main_configuration, read_configuration(scoped_configuration_path)
    )
    descriptor, temporary_path = tempfile.mkstemp(dir=scoped_home, prefix=".config-")
    with os.fdopen(descriptor, "wb") as temporary_file:
        tomli_w.dump(configuration, temporary_file)
    os.replace(temporary_path, scoped_configuration_path)


def main() -> None:
    main_home, scoped_home = (pathlib.Path(argument) for argument in sys.argv[1:3])
    scoped_home.mkdir(parents=True, exist_ok=True)
    share_main_home(main_home, scoped_home)
    write_configuration_with_every_tool(main_home, scoped_home)


if __name__ == "__main__":
    main()
