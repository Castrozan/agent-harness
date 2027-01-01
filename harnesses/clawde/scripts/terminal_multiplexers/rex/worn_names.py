from __future__ import annotations

import json
import os
from pathlib import Path

SERVANT_SEPARATOR = " · "


def worn_names_path() -> Path:
    state_home = os.environ.get("XDG_STATE_HOME") or Path.home() / ".local" / "state"
    return Path(state_home) / "servants" / "rex-worn-names.json"


def read_worn_names() -> dict[str, dict]:
    try:
        return json.loads(worn_names_path().read_text())
    except (OSError, ValueError):
        return {}


def write_worn_names(worn_names: dict[str, dict]) -> None:
    path = worn_names_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    staged_path = path.with_suffix(".staged")
    staged_path.write_text(json.dumps(worn_names, ensure_ascii=False, indent=1))
    os.replace(staged_path, path)


def name_without_servant(
    target_id: str, label: str | None, worn_names: dict[str, dict]
) -> str | None:
    worn = worn_names.get(target_id)
    if worn is None or not label:
        return label
    if label == worn["shown"]:
        return worn["original"]
    return label.removesuffix(SERVANT_SEPARATOR + worn["servant"])
