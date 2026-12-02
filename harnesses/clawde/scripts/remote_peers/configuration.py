import dataclasses
import json
import os
import re
from pathlib import Path

DEFAULT_REPLY_TIMEOUT_SECONDS = 900.0
MAXIMUM_REPLY_TIMEOUT_SECONDS = 2592000.0
DEFAULT_SECRET_HEADER = "X-A2A-Webhook-Secret"
PEER_NAME_PATTERN = re.compile(r"[A-Za-z0-9._-]+")
HTTP_HEADER_NAME_PATTERN = re.compile(r"[A-Za-z0-9-]+")
HTTP_HEADER_VALUE_PREFIX_PATTERN = re.compile(r"[\x20-\x7e]*")
NIX_STORE_PREFIX = "/nix/store/"


class RemotePeerConfigurationError(ValueError):
    pass


@dataclasses.dataclass(frozen=True)
class WebhookDelivery:
    url_file: Path
    secret_file: Path | None
    secret_header: str
    secret_prefix: str = ""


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
    if not isinstance(document, dict):
        raise RemotePeerConfigurationError("the document must be a JSON object")
    entries = document.get("remotePeers", [])
    if not isinstance(entries, list):
        raise RemotePeerConfigurationError("remotePeers must be a list")
    declarations: dict[str, RemotePeerDeclaration] = {}
    rejected_entry_reasons = []
    for position, entry in enumerate(entries):
        try:
            declaration = parse_remote_peer_declaration(entry)
        except RemotePeerConfigurationError as rejection:
            rejected_entry_reasons.append(f"remotePeers[{position}]: {rejection}")
            continue
        if declaration.name in declarations:
            rejected_entry_reasons.append(
                f"remotePeers[{position}]: duplicate peer name {declaration.name}"
            )
            continue
        declarations[declaration.name] = declaration
    return RemotePeerConfiguration(
        tuple(declarations.values()), tuple(rejected_entry_reasons)
    )


def parse_remote_peer_declaration(entry: object) -> RemotePeerDeclaration:
    if not isinstance(entry, dict):
        raise RemotePeerConfigurationError("entry must be a JSON object")
    name = entry.get("name")
    if not isinstance(name, str) or not PEER_NAME_PATTERN.fullmatch(name):
        raise RemotePeerConfigurationError(
            "name must be a nonempty string of letters, digits, '.', '_' or '-'"
        )
    servant = entry.get("servant")
    if servant is not None and (not isinstance(servant, str) or not servant.strip()):
        raise RemotePeerConfigurationError("servant must be a nonempty string")
    harness = entry.get("harness", "remote")
    if not isinstance(harness, str) or not harness:
        raise RemotePeerConfigurationError("harness must be a nonempty string")
    description = entry.get("description") or f"remote peer {name}"
    if not isinstance(description, str):
        raise RemotePeerConfigurationError("description must be a string")
    return RemotePeerDeclaration(
        name=name,
        servant=servant,
        harness=harness,
        description=description,
        reply_timeout_seconds=parse_reply_timeout_seconds(entry),
        delivery=parse_webhook_delivery(entry.get("delivery")),
    )


def parse_reply_timeout_seconds(entry: dict) -> float:
    timeout = entry.get("replyTimeoutSeconds", DEFAULT_REPLY_TIMEOUT_SECONDS)
    if isinstance(timeout, bool) or not isinstance(timeout, (int, float)):
        raise RemotePeerConfigurationError("replyTimeoutSeconds must be a number")
    if not 0 < timeout <= MAXIMUM_REPLY_TIMEOUT_SECONDS:
        raise RemotePeerConfigurationError(
            "replyTimeoutSeconds must be a finite number above 0 and at most "
            f"{MAXIMUM_REPLY_TIMEOUT_SECONDS:g} (30 days)"
        )
    return float(timeout)


def parse_webhook_delivery(delivery: object) -> WebhookDelivery:
    if not isinstance(delivery, dict):
        raise RemotePeerConfigurationError("delivery must be a JSON object")
    if delivery.get("type") != "webhook":
        raise RemotePeerConfigurationError("delivery.type must be webhook")
    secret_header = delivery.get("secretHeader", DEFAULT_SECRET_HEADER)
    if not isinstance(secret_header, str) or not HTTP_HEADER_NAME_PATTERN.fullmatch(
        secret_header
    ):
        raise RemotePeerConfigurationError(
            "delivery.secretHeader must be an HTTP header name"
        )
    secret_file = delivery.get("secretFile")
    secret_prefix = delivery.get("secretPrefix", "")
    if not isinstance(
        secret_prefix, str
    ) or not HTTP_HEADER_VALUE_PREFIX_PATTERN.fullmatch(secret_prefix):
        raise RemotePeerConfigurationError(
            "delivery.secretPrefix must be printable ASCII without line breaks"
        )
    if secret_prefix and secret_file is None:
        raise RemotePeerConfigurationError(
            "delivery.secretPrefix needs delivery.secretFile"
        )
    return WebhookDelivery(
        url_file=parse_private_file_path(delivery.get("urlFile"), "delivery.urlFile"),
        secret_file=None
        if secret_file is None
        else parse_private_file_path(secret_file, "delivery.secretFile"),
        secret_header=secret_header,
        secret_prefix=secret_prefix,
    )


def parse_private_file_path(candidate: object, field_name: str) -> Path:
    if not isinstance(candidate, str) or not candidate:
        raise RemotePeerConfigurationError(f"{field_name} must be a file path")
    expanded = Path(os.path.expanduser(candidate))
    if not expanded.is_absolute():
        raise RemotePeerConfigurationError(f"{field_name} must be an absolute path")
    if str(expanded).startswith(NIX_STORE_PREFIX):
        raise RemotePeerConfigurationError(
            f"{field_name} must not point into the world-readable Nix store"
        )
    return expanded
