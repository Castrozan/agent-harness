import dataclasses
import os
import re
from pathlib import Path

DEFAULT_REPLY_TIMEOUT_SECONDS = 900.0
MAXIMUM_REPLY_TIMEOUT_SECONDS = 2592000.0
DEFAULT_AUTHENTICATION_HEADER_NAME = "X-A2A-Webhook-Secret"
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
    authentication_header_name: str
    secret_prefix: str = ""


def parse_peer_name(candidate: object) -> str:
    if not isinstance(candidate, str) or not PEER_NAME_PATTERN.fullmatch(candidate):
        raise RemotePeerConfigurationError(
            "name must be a nonempty string of letters, digits, '.', '_' or '-'"
        )
    return candidate


def parse_servant(candidate: object) -> str | None:
    if candidate is not None and (
        not isinstance(candidate, str) or not candidate.strip()
    ):
        raise RemotePeerConfigurationError("servant must be a nonempty string")
    return candidate


def parse_harness(candidate: object) -> str:
    if not isinstance(candidate, str) or not candidate:
        raise RemotePeerConfigurationError("harness must be a nonempty string")
    return candidate


def parse_description(candidate: object, peer_name: str) -> str:
    description = candidate or f"remote peer {peer_name}"
    if not isinstance(description, str):
        raise RemotePeerConfigurationError("description must be a string")
    return description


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
    secret_file = delivery.get("secretFile")
    authentication_header_name = parse_authentication_header_name(
        delivery.get("secretHeader", DEFAULT_AUTHENTICATION_HEADER_NAME)
    )
    secret_prefix = parse_secret_prefix(delivery.get("secretPrefix", ""), secret_file)
    return WebhookDelivery(
        url_file=parse_private_file_path(delivery.get("urlFile"), "delivery.urlFile"),
        secret_file=None
        if secret_file is None
        else parse_private_file_path(secret_file, "delivery.secretFile"),
        authentication_header_name=authentication_header_name,
        secret_prefix=secret_prefix,
    )


def parse_authentication_header_name(candidate: object) -> str:
    if not isinstance(candidate, str) or not HTTP_HEADER_NAME_PATTERN.fullmatch(
        candidate
    ):
        raise RemotePeerConfigurationError(
            "delivery.secretHeader must be an HTTP header name"
        )
    return candidate


def parse_secret_prefix(candidate: object, secret_file: object) -> str:
    if not isinstance(candidate, str) or not HTTP_HEADER_VALUE_PREFIX_PATTERN.fullmatch(
        candidate
    ):
        raise RemotePeerConfigurationError(
            "delivery.secretPrefix must be printable ASCII without line breaks"
        )
    if candidate and secret_file is None:
        raise RemotePeerConfigurationError(
            "delivery.secretPrefix needs delivery.secretFile"
        )
    return candidate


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
