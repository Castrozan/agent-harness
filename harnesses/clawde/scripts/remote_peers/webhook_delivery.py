import http.client
import ipaddress
import json
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from .configuration import WebhookDelivery
from .webhook_payload import WEBHOOK_PROTOCOL, WEBHOOK_PROTOCOL_VERSION

WEBHOOK_REQUEST_TIMEOUT_SECONDS = 5.0
MAXIMUM_WEBHOOK_RESPONSE_BYTES_READ = 65536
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


def validated_webhook_url(url: str) -> str:
    try:
        parsed = urllib.parse.urlsplit(url)
    except ValueError as malformed:
        raise WebhookDeliveryFailure("webhook url is malformed") from malformed
    if parsed.scheme == "https" and parsed.hostname:
        return url
    if parsed.scheme == "http" and is_loopback_host(parsed.hostname):
        return url
    raise WebhookDeliveryFailure(
        "webhook url must use https (plain http is accepted only for loopback)"
    )


def webhook_request_headers(delivery: WebhookDelivery) -> dict[str, str]:
    headers = {"Content-Type": "application/json", "User-Agent": WEBHOOK_USER_AGENT}
    if delivery.secret_file is not None:
        headers[delivery.secret_header] = read_private_file(
            delivery.secret_file, "webhook secret not configured"
        )
    return headers


class RefuseEveryRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, request, fp, code, message, headers, new_url):
        return None


WEBHOOK_OPENER = urllib.request.build_opener(
    RefuseEveryRedirect, urllib.request.ProxyHandler({})
)


def transport_failure_reason(failure: BaseException) -> str:
    reason = getattr(failure, "reason", failure)
    description = type(reason).__name__
    strerror = getattr(reason, "strerror", None)
    return f"{description} ({strerror})" if strerror else description


def post_webhook_payload(delivery: WebhookDelivery, payload: dict) -> None:
    url = validated_webhook_url(
        read_private_file(delivery.url_file, "webhook not configured")
    )
    request = urllib.request.Request(
        url=url,
        data=json.dumps(payload).encode("utf-8"),
        headers=webhook_request_headers(delivery),
        method="POST",
    )
    try:
        with WEBHOOK_OPENER.open(
            request, timeout=WEBHOOK_REQUEST_TIMEOUT_SECONDS
        ) as response:
            response.read(MAXIMUM_WEBHOOK_RESPONSE_BYTES_READ)
    except urllib.error.HTTPError as refused:
        refused.close()
        raise WebhookDeliveryFailure(f"webhook answered HTTP {refused.code}") from None
    except (OSError, ValueError, http.client.HTTPException) as unreachable:
        raise WebhookDeliveryFailure(
            f"webhook unreachable: {transport_failure_reason(unreachable)}"
        ) from None
