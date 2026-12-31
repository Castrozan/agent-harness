#!/usr/bin/env python3

from __future__ import annotations

import json
import os
from pathlib import Path


def fleet_declaration_path() -> Path:
    configuration_home = os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config"
    return Path(configuration_home) / "servants" / "fleet.json"


def declared_fleet() -> tuple[str, list[str]]:
    try:
        declaration = json.loads(fleet_declaration_path().read_text())
    except (OSError, ValueError):
        return "", []
    return declaration["machine"], declaration["machines"]


def _ownership_score(machine: str, servant_name: str) -> bytes:
    pair = f"{machine}\x00{servant_name}".encode("utf-8")
    import hashlib

    return hashlib.sha256(pair).digest()


def machine_owning(servant_name: str, machines: list[str]) -> str:
    return max(machines, key=lambda machine: _ownership_score(machine, servant_name))


def names_owned_by_this_machine(servant_names: list[str]) -> set[str]:
    machine, machines = declared_fleet()
    if machine not in machines:
        return set(servant_names)
    return {
        servant_name
        for servant_name in servant_names
        if machine_owning(servant_name, machines) == machine
    }
