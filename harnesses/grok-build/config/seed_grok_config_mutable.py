from __future__ import annotations

import json
import os
import pathlib
import sys
import time
import tomllib

import tomli_w

from grok_runtime_configuration import merge_runtime_preserved_configuration

secret_file_wait_seconds = 10
secret_file_retry_seconds = 0.1


def read_required_toml_document(document_path: pathlib.Path) -> dict:
    with document_path.open("rb") as document_stream:
        return tomllib.load(document_stream)


def read_optional_toml_document(document_path: pathlib.Path) -> dict | None:
    try:
        return read_required_toml_document(document_path)
    except FileNotFoundError:
        return {}
    except (tomllib.TOMLDecodeError, OSError) as error:
        print(
            f"WARNING: {document_path} is not readable TOML, leaving it untouched: {error}",
            file=sys.stderr,
        )
        return None


def read_secret_file(secret_file_path: str) -> str:
    deadline = time.monotonic() + secret_file_wait_seconds
    secret_path = pathlib.Path(secret_file_path).expanduser()
    while True:
        try:
            secret_value = secret_path.read_text("utf-8").strip()
            if secret_value:
                return secret_value
        except OSError:
            pass
        remaining_seconds = deadline - time.monotonic()
        if remaining_seconds <= 0:
            return ""
        time.sleep(min(secret_file_retry_seconds, remaining_seconds))


def inject_mcp_server_bearer_token_files(
    config_data: dict, raw_token_files: str
) -> bool:
    if not raw_token_files:
        return False
    server_name_to_token_file = json.loads(raw_token_files)
    if not server_name_to_token_file:
        return False
    mcp_servers = config_data.get("mcp_servers")
    if not isinstance(mcp_servers, dict):
        return False
    injected_any = False
    for server_name, token_file in server_name_to_token_file.items():
        server_config = mcp_servers.get(server_name)
        if not isinstance(server_config, dict):
            continue
        token = read_secret_file(token_file)
        if not token:
            continue
        headers = dict(server_config.get("headers") or {})
        headers["Authorization"] = f"Bearer {token}"
        server_config["headers"] = headers
        injected_any = True
    return injected_any


def seed_config(
    grok_config_path: pathlib.Path,
    nix_source_path: pathlib.Path,
    raw_token_files: str = "",
) -> bool:
    nix_source = read_required_toml_document(nix_source_path)
    current_config = read_optional_toml_document(grok_config_path)
    if current_config is None:
        return False
    merged_config = merge_runtime_preserved_configuration(nix_source, current_config)
    has_secrets = inject_mcp_server_bearer_token_files(merged_config, raw_token_files)
    grok_config_path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = grok_config_path.with_suffix(".toml.tmp")
    try:
        temporary_path.write_bytes(tomli_w.dumps(merged_config).encode("utf-8"))
        temporary_path.chmod(0o600 if has_secrets else 0o644)
        temporary_path.replace(grok_config_path)
    finally:
        temporary_path.unlink(missing_ok=True)
    return True


def main() -> None:
    grok_config_path = pathlib.Path(
        os.environ.get("GROK_CONFIG_FILE", "~/.grok/config.toml")
    ).expanduser()
    nix_source_path = pathlib.Path(
        os.environ.get("NIX_SOURCE", "~/.grok/config.toml.nix-source")
    ).expanduser()
    raw_token_files = os.environ.get("GROK_MCP_SERVER_BEARER_TOKEN_FILES", "")
    seed_config(grok_config_path, nix_source_path, raw_token_files)


if __name__ == "__main__":
    main()
