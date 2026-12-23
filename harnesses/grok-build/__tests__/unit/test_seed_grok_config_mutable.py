import json
import stat
import sys
import tomllib
from pathlib import Path

import tomli_w

CONFIG_DIR = Path(__file__).resolve().parents[2] / "config"
sys.path.insert(0, str(CONFIG_DIR))

from grok_runtime_configuration import merge_runtime_preserved_configuration  # noqa: E402
from seed_grok_config_mutable import seed_config  # noqa: E402


def test_merge_preserves_runtime_sections_and_overwrites_managed_keys():
    nix_source = {
        "cli": {"auto_update": False},
        "compat": {"claude": {"rules": False, "hooks": False}},
        "hooks": {
            "Stop": [{"hooks": [{"type": "command", "command": "run --surface=grok"}]}]
        },
    }
    current = {
        "cli": {"auto_update": True},
        "marketplace": {
            "official_marketplace_auto_installed": True,
            "sources": [
                {
                    "name": "xAI Official",
                    "git": "https://github.com/xai-org/plugin-marketplace.git",
                }
            ],
        },
        "models": {"default": "grok-4.7"},
    }

    merged = merge_runtime_preserved_configuration(nix_source, current)

    assert merged["cli"]["auto_update"] is False
    assert merged["compat"]["claude"]["hooks"] is False
    assert merged["marketplace"]["official_marketplace_auto_installed"] is True
    assert merged["models"]["default"] == "grok-4.7"


def test_seed_config_writes_mutable_file_and_injects_bearer_token(tmp_path):
    nix_source_path = tmp_path / "config.toml.nix-source"
    live_config_path = tmp_path / "config.toml"
    token_path = tmp_path / "mcp-token"
    token_path.write_text("secret-token-value\n", encoding="utf-8")

    nix_source_path.write_bytes(
        tomli_w.dumps(
            {
                "cli": {"auto_update": False},
                "mcp_servers": {"private_http": {"url": "https://example.test/mcp"}},
            }
        ).encode("utf-8")
    )
    live_config_path.write_bytes(
        tomli_w.dumps({"marketplace": {"default_skills_installs_purged": True}}).encode(
            "utf-8"
        )
    )

    seeded = seed_config(
        live_config_path,
        nix_source_path,
        json.dumps({"private_http": str(token_path)}),
    )

    assert seeded is True
    written = tomllib.loads(live_config_path.read_text(encoding="utf-8"))
    assert written["cli"]["auto_update"] is False
    assert written["marketplace"]["default_skills_installs_purged"] is True
    assert (
        written["mcp_servers"]["private_http"]["headers"]["Authorization"]
        == "Bearer secret-token-value"
    )
    assert stat.S_IMODE(live_config_path.stat().st_mode) == 0o600


def test_seed_config_leaves_corrupt_toml_untouched(tmp_path):
    nix_source_path = tmp_path / "config.toml.nix-source"
    live_config_path = tmp_path / "config.toml"
    nix_source_path.write_bytes(
        tomli_w.dumps({"cli": {"auto_update": False}}).encode("utf-8")
    )
    live_config_path.write_text("not = [valid toml", encoding="utf-8")

    seeded = seed_config(live_config_path, nix_source_path)

    assert seeded is False
    assert live_config_path.read_text(encoding="utf-8") == "not = [valid toml"
