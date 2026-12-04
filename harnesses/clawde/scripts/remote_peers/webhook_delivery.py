import http.client
import ipaddress
import json
import urllib.parse
from pathlib import Path

from .peer_declaration_fields import WebhookDelivery
from .webhook_payload import WEBHOOK_PROTOCOL, WEBHOOK_PROTOCOL_VERSION

WEBHOOK_REQUEST_TIMEOUT_SECONDS = 5.0
WEBHOOK_USER_AGENT = f"{WEBHOOK_PROTOCOL}/{WEBHOOK_PROTOCOL_VERSION}"
LOOPBACK_HOST_NAMES = frozenset({"localhost"})


class WebhookDeliveryFailure(Exception):
    pass


def read_private_file(path: Path, missing_reason: str) -> str:
    try:
        content = path.read_text(encoding="utf-8").strip()
    except FileNotFoundError as missing:
        raise WebhookDeliveryFailure(
            f"{missing_reason}: {path} does not exist"
        ) from missing
    except (OSError, UnicodeDecodeError) as unreadable:
        raise WebhookDeliveryFailure(
            f"{missing_reason}: {path} is unreadable ({type(unreadable).__name__})"
        ) from unreadable
    if not content:
        raise WebhookDeliveryFailure(f"{missing_reason}: {path} is empty")
    return content


def is_loopback_host(host: str | None) -> bool:
    if not host:
        return False
    if host in LOOPBACK_HOST_NAMES:
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def is_permitted_webhook_endpoint(parsed: urllib.parse.SplitResult) -> bool:
    if parsed.scheme == "https":
        return bool(parsed.hostname)
    return parsed.scheme == "http" and is_loopback_host(parsed.hostname)


def validated_webhook_url(url: str) -> str:
    try:
        parsed = urllib.parse.urlsplit(url)
    except ValueError as malformed:
        raise WebhookDeliveryFailure("webhook url is malformed") from malformed
    if not is_permitted_webhook_endpoint(parsed):
        raise WebhookDeliveryFailure(
            "webhook url must use https (plain http is accepted only for loopback)"
        )
    return url


def webhook_request_headers(delivery: WebhookDelivery) -> dict[str, str]:
    headers = {"Content-Type": "application/json", "User-Agent": WEBHOOK_USER_AGENT}
    if delivery.secret_file is not None:
        headers[delivery.authentication_header_name] = (
            delivery.secret_prefix
            + read_private_file(delivery.secret_file, "webhook secret not configured")
        )
    return headers


def transport_failure_reason(failure: BaseException) -> str:
    reason = getattr(failure, "reason", failure)
    description = type(reason).__name__
    strerror = getattr(reason, "strerror", None)
    return f"{description} ({strerror})" if strerror else description


def open_webhook_connection(parsed: urllib.parse.SplitResult):
    connection_class = (
        http.client.HTTPSConnection
        if parsed.scheme == "https"
        else http.client.HTTPConnection
    )
    return connection_class(
        parsed.hostname, parsed.port, timeout=WEBHOOK_REQUEST_TIMEOUT_SECONDS
    )


def webhook_request_target(parsed: urllib.parse.SplitResult) -> str:
    target = parsed.path or "/"
    return f"{target}?{parsed.query}" if parsed.query else target


def post_without_following_redirects(
    url: str, body: bytes, headers: dict[str, str]
) -> int:
    parsed = urllib.parse.urlsplit(url)
    connection = open_webhook_connection(parsed)
    try:
        connection.request(
            "POST", webhook_request_target(parsed), body=body, headers=headers
        )
        return connection.getresponse().status
    finally:
        connection.close()


def post_webhook_payload(delivery: WebhookDelivery, payload: dict) -> None:
    url = validated_webhook_url(
        read_private_file(delivery.url_file, "webhook not configured")
    )
    body = json.dumps(payload).encode("utf-8")
    headers = webhook_request_headers(delivery)
    try:
        status = post_without_following_redirects(url, body, headers)
    except (OSError, ValueError, http.client.HTTPException) as unreachable:
        raise WebhookDeliveryFailure(
            f"webhook unreachable: {transport_failure_reason(unreachable)}"
        ) from None
    if not 200 <= status < 300:
        raise WebhookDeliveryFailure(f"webhook answered HTTP {status}")
