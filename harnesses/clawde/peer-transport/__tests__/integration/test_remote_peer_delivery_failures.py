import json

import pytest
from remote_peer_daemon_requests import (
    LEAK_CANARY,
    WEBHOOK_PATH,
    reply,
    request_json,
    send_task,
)


def assert_reveals_no_secret(document):
    serialized = json.dumps(document)
    assert LEAK_CANARY not in serialized
    assert WEBHOOK_PATH not in serialized


def remove_url_file(fleet):
    fleet.url_file.unlink()


def remove_secret_file(fleet):
    fleet.secret_file.unlink()


def point_at_a_closed_loopback_port(fleet):
    fleet.url_file.write_text(f"http://127.0.0.1:9{WEBHOOK_PATH}", encoding="utf-8")


def point_at_plain_http_off_loopback(fleet):
    fleet.url_file.write_text("http://hooks.example/a2a", encoding="utf-8")


@pytest.mark.parametrize("status_code", [400, 404, 500, 503, 307])
def test_a_refusing_or_redirecting_webhook_fails_the_task_and_never_receives_a_second_delivery(
    remote_fleet, second_fake_webhook, status_code
):
    remote_fleet.webhook.status_code = status_code
    remote_fleet.webhook.redirect_location = second_fake_webhook.url
    status, task = send_task(remote_fleet, "hello — Gawain")
    assert status == 502
    assert task["state"] == "failed"
    assert task["errorMessage"] == (
        f"delivery to Gardas failed: webhook answered HTTP {status_code}"
    )
    assert_reveals_no_secret(task)
    assert second_fake_webhook.deliveries == []


@pytest.mark.parametrize(
    ("prepare", "failure"),
    [
        (remove_url_file, "webhook not configured: "),
        (remove_secret_file, "webhook secret not configured: "),
        (point_at_a_closed_loopback_port, "webhook unreachable: "),
        (point_at_plain_http_off_loopback, "webhook url must use https"),
    ],
)
def test_a_delivery_that_cannot_be_attempted_fails_cleanly_and_sends_nothing(
    remote_fleet, prepare, failure
):
    prepare(remote_fleet)
    status, task = send_task(remote_fleet, "hello — Gawain")
    assert status == 502
    assert task["errorMessage"].startswith(f"delivery to Gardas failed: {failure}")
    assert "hooks.example" not in task["errorMessage"]
    assert_reveals_no_secret(task)
    assert remote_fleet.webhook.deliveries == []


def test_a_notification_is_forwarded_with_its_claimed_sender(remote_fleet):
    status, receipt = request_json(
        remote_fleet.endpoint,
        "POST",
        "/agents/Gardas/messages",
        {"claimedSender": "Gawain", "content": "deploy finished"},
    )
    assert status == 202
    assert receipt["deliveryState"] == "delivered"
    (delivery,) = remote_fleet.webhook.deliveries
    assert delivery.payload["kind"] == "notification"
    assert delivery.payload["notificationId"] == receipt["id"]
    assert delivery.payload["sender"] == "Gawain"
    assert delivery.payload["message"] == "deploy finished"
    assert delivery.payload["reply"] is None
    inbox = request_json(remote_fleet.endpoint, "GET", "/agents/Gardas/messages")
    assert inbox == (
        200,
        {"recipient": "Gardas", "transport": "webhook", "messages": []},
    )


def test_a_refused_notification_answers_502(remote_fleet):
    remote_fleet.webhook.status_code = 500
    status, refusal = request_json(
        remote_fleet.endpoint,
        "POST",
        "/agents/Gardas/messages",
        {"claimedSender": "Gawain", "content": "deploy finished"},
    )
    assert status == 502
    assert refusal == {
        "error": "webhook_delivery_failed",
        "detail": "delivery to Gardas failed: webhook answered HTTP 500",
    }


def test_a_2xx_answer_is_acceptance_even_when_its_body_never_arrives(
    remote_fleet, transport, monkeypatch
):
    monkeypatch.setattr(transport.delivery, "WEBHOOK_REQUEST_TIMEOUT_SECONDS", 0.3)
    remote_fleet.webhook.status_code = 200
    remote_fleet.webhook.stalled_body_seconds = 1.0
    status, task = send_task(remote_fleet, "hello — Gawain")
    assert status == 201
    assert task["state"] == "working"
    assert reply(remote_fleet, task["id"], {"output": "done"})[0] == 200
