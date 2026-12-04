import dataclasses
import json
import os
from pathlib import Path

from .peer_declaration_fields import (
    RemotePeerConfigurationError,
    WebhookDelivery,
    parse_description,
    parse_harness,
    parse_peer_name,
    parse_reply_timeout_seconds,
    parse_servant,
    parse_webhook_delivery,
)


@dataclasses.dataclass(frozen=True)
class RemotePeerDeclaration:
    name: str
    servant: str | None
    harness: str
    description: str
    reply_timeout_seconds: float
    delivery: WebhookDelivery


@dataclasses.dataclass(frozen=True)
class RemotePeerConfiguration:
    declarations: tuple[RemotePeerDeclaration, ...]
    rejected_entry_reasons: tuple[str, ...]


@dataclasses.dataclass(frozen=True)
class ConfigurationFileFingerprint:
    resolved_path: str
    modification_time_nanoseconds: int
    size_bytes: int
    inode: int


def fingerprint_configuration_file(
    configuration_path: Path,
) -> ConfigurationFileFingerprint | None:
    try:
        status = configuration_path.stat()
    except OSError:
        return None
    return ConfigurationFileFingerprint(
        resolved_path=os.path.realpath(configuration_path),
        modification_time_nanoseconds=status.st_mtime_ns,
        size_bytes=status.st_size,
        inode=status.st_ino,
    )


def read_remote_peer_configuration(configuration_path: Path) -> RemotePeerConfiguration:
    try:
        document = json.loads(configuration_path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return RemotePeerConfiguration((), ())
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as unreadable:
        raise RemotePeerConfigurationError(
            f"{configuration_path} is not readable JSON: {type(unreadable).__name__}"
        ) from unreadable
    return parse_remote_peer_configuration(document)


def parse_remote_peer_configuration(document: object) -> RemotePeerConfiguration:
    declarations: dict[str, RemotePeerDeclaration] = {}
    rejected_entry_reasons = []
    for position, entry in enumerate(remote_peer_entries(document)):
        try:
            declaration = parse_remote_peer_declaration(entry)
            reject_duplicate_peer_name(declaration.name, declarations)
        except RemotePeerConfigurationError as rejection:
            rejected_entry_reasons.append(f"remotePeers[{position}]: {rejection}")
        else:
            declarations[declaration.name] = declaration
    return RemotePeerConfiguration(
        tuple(declarations.values()), tuple(rejected_entry_reasons)
    )


def remote_peer_entries(document: object) -> list:
    if not isinstance(document, dict):
        raise RemotePeerConfigurationError("the document must be a JSON object")
    entries = document.get("remotePeers", [])
    if not isinstance(entries, list):
        raise RemotePeerConfigurationError("remotePeers must be a list")
    return entries


def reject_duplicate_peer_name(name: str, declarations: dict) -> None:
    if name in declarations:
        raise RemotePeerConfigurationError(f"duplicate peer name {name}")


def parse_remote_peer_declaration(entry: object) -> RemotePeerDeclaration:
    if not isinstance(entry, dict):
        raise RemotePeerConfigurationError("entry must be a JSON object")
    name = parse_peer_name(entry.get("name"))
    return RemotePeerDeclaration(
        name=name,
        servant=parse_servant(entry.get("servant")),
        harness=parse_harness(entry.get("harness", "remote")),
        description=parse_description(entry.get("description"), name),
        reply_timeout_seconds=parse_reply_timeout_seconds(entry),
        delivery=parse_webhook_delivery(entry.get("delivery")),
    )
