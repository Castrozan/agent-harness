import json
import shlex

import pytest
from hypothesis import given
from hypothesis import strategies as strategies
from remote_peers.webhook_delivery import WebhookDeliveryFailure, validated_webhook_url
from remote_peers.webhook_payload import (
    SIGNATURE_SEPARATOR,
    WebhookMessage,
    WebhookOrigin,
    build_webhook_payload,
    sender_signed_into,
)

ORIGIN = WebhookOrigin("kira", "http://127.0.0.1:7000")
SENDER_NAMES = strategies.text(
    strategies.characters(blacklist_characters="\r\n—", blacklist_categories=("Cs",)),
    min_size=1,
).filter(lambda name: name.strip() and not name[-1].isspace())


@given(strategies.text(), SENDER_NAMES)
def test_the_sender_is_whatever_the_cli_appended_last(text, sender):
    assert sender_signed_into(f"{text}{SIGNATURE_SEPARATOR}{sender}") == sender.strip()


@given(strategies.text().filter(lambda text: SIGNATURE_SEPARATOR not in text))
def test_unsigned_text_has_no_sender(text):
    assert sender_signed_into(text) is None


def task_message(message="hello — Gawain"):
    return WebhookMessage(
        kind="task",
        peer_name="Gardas",
        task_id="task-1",
        notification_id=None,
        sender=sender_signed_into(message),
        message=message,
        created_at_epoch_seconds=0,
        expires_at_epoch_seconds=900,
    )


def test_a_task_payload_tells_a_cold_agent_everything_it_needs_to_reply():
    payload = build_webhook_payload(task_message(), ORIGIN)
    assert {key: payload[key] for key in payload if key != "reply"} == {
        "protocol": "clawde-a2a-webhook",
        "version": 1,
        "kind": "task",
        "peer": "Gardas",
        "taskId": "task-1",
        "notificationId": None,
        "sender": "Gawain",
        "message": "hello — Gawain",
        "machine": {"hostname": "kira"},
        "daemon": {"baseUrl": "http://127.0.0.1:7000"},
        "createdAt": "1970-01-01T00:00:00Z",
        "expiresAt": "1970-01-01T00:15:00Z",
        "replyExpected": True,
    }
    reply = payload["reply"]
    assert reply["url"] == "http://127.0.0.1:7000/agents/Gardas/tasks/task-1/reply"
    assert reply["method"] == "POST"
    assert reply["allowedStates"] == ["completed", "failed"]
    assert shlex.split(reply["command"])[-1] == reply["url"]
    assert "kira" in reply["instructions"]


def test_a_notification_payload_expects_no_reply():
    payload = build_webhook_payload(
        WebhookMessage(
            kind="notification",
            peer_name="Gardas",
            task_id=None,
            notification_id="note-1",
            sender="Gawain",
            message="fyi",
            created_at_epoch_seconds=0,
            expires_at_epoch_seconds=None,
        ),
        ORIGIN,
    )
    assert payload["kind"] == "notification"
    assert payload["notificationId"] == "note-1"
    assert payload["replyExpected"] is False
    assert payload["reply"] is None
    assert payload["expiresAt"] is None


@given(strategies.text())
def test_every_message_survives_the_json_round_trip(message):
    payload = build_webhook_payload(task_message(message), ORIGIN)
    assert json.loads(json.dumps(payload))["message"] == message


@pytest.mark.parametrize(
    "url",
    ["https://hooks.example/a2a", "http://127.0.0.1:9/a", "http://localhost/a"],
)
def test_https_and_loopback_http_are_accepted(url):
    assert validated_webhook_url(url) == url


@pytest.mark.parametrize(
    "url", ["http://hooks.example/a2a", "ftp://hooks.example/a", "not a url", ""]
)
def test_other_urls_are_refused_without_echoing_them(url):
    with pytest.raises(WebhookDeliveryFailure) as refusal:
        validated_webhook_url(url)
    assert "hooks.example" not in str(refusal.value)
