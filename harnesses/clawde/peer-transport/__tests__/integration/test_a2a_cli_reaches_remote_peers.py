import json
import os
import shutil
import subprocess

import pytest

A2A_EXECUTABLE = shutil.which("a2a")
CURL_EXECUTABLE = shutil.which("curl")

pytestmark = pytest.mark.skipif(
    A2A_EXECUTABLE is None or CURL_EXECUTABLE is None,
    reason="the packaged transport check puts the a2a client and curl on PATH",
)


def run_a2a(fleet, *arguments):
    isolated_path = os.pathsep.join(
        {os.path.dirname(A2A_EXECUTABLE), os.path.dirname(CURL_EXECUTABLE)}
    )
    return subprocess.run(
        [A2A_EXECUTABLE, "--daemon", fleet.endpoint, *arguments],
        capture_output=True,
        text=True,
        timeout=30,
        env={"PATH": isolated_path, "HOME": os.environ.get("HOME", "/tmp")},
        check=False,
    )


def answer_like_a_bot_running_the_reply_command(answer):
    def run_reply_command(payload):
        subprocess.run(
            ["/bin/sh", "-c", payload["reply"]["command"]],
            input=json.dumps({"output": answer, "state": "completed"}),
            capture_output=True,
            text=True,
            timeout=10,
            env={"PATH": os.path.dirname(CURL_EXECUTABLE)},
            check=True,
        )

    return run_reply_command


def test_a2a_list_shows_the_remote_peer(remote_fleet):
    listing = run_a2a(remote_fleet, "list")
    assert listing.returncode == 0, listing.stderr
    rows = [row.split("\t") for row in listing.stdout.splitlines()]
    assert ["Gardas", "Gardas", "grok", "", "-", "Grok bot"] in rows


@pytest.mark.parametrize("target", ["Gardas", "gardas"])
def test_a2a_ask_returns_the_answer_the_bot_posts_back(remote_fleet, target):
    remote_fleet.webhook.on_delivery = answer_like_a_bot_running_the_reply_command(
        "AP-1 shipped"
    )
    asked = run_a2a(
        remote_fleet, "ask", target, "status of AP-1?", "--sender", "Gawain"
    )
    assert asked.returncode == 0, asked.stderr
    assert asked.stdout.strip() == "AP-1 shipped"
    (delivery,) = remote_fleet.webhook.deliveries
    assert delivery.payload["sender"] == "Gawain"
    assert delivery.payload["message"] == "status of AP-1? — Gawain"


def test_a2a_send_prints_the_task_id_the_webhook_received(remote_fleet):
    sent = run_a2a(
        remote_fleet, "send", "Gardas", "background job", "--sender", "Gawain"
    )
    assert sent.returncode == 0, sent.stderr
    (delivery,) = remote_fleet.webhook.deliveries
    assert sent.stdout.strip() == delivery.payload["taskId"]


def test_a2a_notify_forwards_the_notification(remote_fleet):
    notified = run_a2a(remote_fleet, "notify", "Gardas", "fyi", "--sender", "Gawain")
    assert notified.returncode == 0, notified.stderr
    (delivery,) = remote_fleet.webhook.deliveries
    assert delivery.payload["kind"] == "notification"
    assert json.loads(notified.stdout)["id"] == delivery.payload["notificationId"]


def test_a2a_ask_reports_an_unconfigured_webhook_instead_of_hanging(remote_fleet):
    remote_fleet.url_file.unlink()
    asked = run_a2a(remote_fleet, "ask", "Gardas", "hello", "--sender", "Gawain")
    assert asked.returncode == 1
    assert "webhook not configured" in asked.stderr
