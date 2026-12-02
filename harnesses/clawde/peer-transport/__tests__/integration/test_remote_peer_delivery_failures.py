import json

import pytest
from remote_peer_daemon_requests import (
    WEBHOOK_PATH,
    WEBHOOK_SECRET,
    reply,
    request_json,
    send_task,
)


def assert_reveals_no_secret(document):
    serialized = json.dumps(document)
    assert WEBHOOK_SECRET not in serialized
    assert WEBHOOK_PATH not in serialized


@pytest.mark.parametrize("status_code", [400, 404, 500, 503])
def test_a_refusing_webhook_fails_the_task_and_answers_502(remote_fleet, status_code):
    remote_fleet.webhook.status_code = status_code
    status, task = send_task(remote_fleet, "hello — Gawain")
    assert status == 502
    assert task["state"] == "failed"
    assert task["errorMessage"] == (
        f"delivery to Gardas failed: webhook answered HTTP {status_code}"
    )
    assert_reveals_no_secret(task)


def test_a_missing_url_file_fails_cleanly_as_not_configured(remote_fleet):
    remote_fleet.url_file.unlink()
    status, task = send_task(remote_fleet, "hello — Gawain")
    assert status == 502
    assert task["errorMessage"].startswith(
        "delivery to Gardas failed: webhook not configured: "
    )
    assert remote_fleet.webhook.deliveries == []


def test_a_missing_secret_file_sends_nothing_unauthenticated(remote_fleet):
    remote_fleet.secret_file.unlink()
    status, task = send_task(remote_fleet, "hello — Gawain")
    assert status == 502
    assert "webhook secret not configured" in task["errorMessage"]
    assert remote_fleet.webhook.deliveries == []


def test_an_unreachable_webhook_fails_without_echoing_its_url(remote_fleet):
    remote_fleet.url_file.write_text(
        f"http://127.0.0.1:9{WEBHOOK_PATH}", encoding="utf-8"
    )
    status, task = send_task(remote_fleet, "hello — Gawain")
    assert status == 502
    assert task["errorMessage"].startswith(
        "delivery to Gardas failed: webhook unreachable: "
    )
    assert_reveals_no_secret(task)


def test_a_plain_http_url_off_loopback_is_refused(remote_fleet):
    remote_fleet.url_file.write_text("http://hooks.example/a2a", encoding="utf-8")
    status, task = send_task(remote_fleet, "hello — Gawain")
    assert status == 502
    assert "must use https" in task["errorMessage"]
    assert "hooks.example" not in task["errorMessage"]


def test_a_redirect_is_refused_so_the_secret_never_follows_it(
    remote_fleet, second_fake_webhook
):
    remote_fleet.webhook.status_code = 307
    remote_fleet.webhook.redirect_location = second_fake_webhook.url
    status, task = send_task(remote_fleet, "hello — Gawain")
    assert status == 502
    assert task["errorMessage"].endswith("webhook answered HTTP 307")
    assert second_fake_webhook.deliveries == []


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


def test_a_non_finite_reply_timeout_drops_the_entry_instead_of_failing_requests(
    remote_fleet,
):
    remote_fleet.declare(remote_fleet.gardas_entry(replyTimeoutSeconds=float("nan")))
    assert any("replyTimeoutSeconds" in report for report in remote_fleet.reports)
    status, unknown = send_task(remote_fleet, "hello — Gawain")
    assert status == 404
    assert unknown["attached"] == ["Gawain"]
