import http.client
import json
import socket
import time
import urllib.parse

from remote_peer_daemon_requests import (
    WEBHOOK_PATH,
    WEBHOOK_SECRET,
    read_task,
    reply,
    request_json,
    send_task,
)


def test_the_remote_peer_is_listed_beside_herdr_peers_without_a_pane(remote_fleet):
    status, directory = request_json(remote_fleet.endpoint, "GET", "/agents")
    entries = {entry["name"]: entry for entry in directory["agents"]}
    assert status == 200
    assert entries["Gawain"]["transport"] == "herdr"
    assert entries["Gardas"] == {
        "name": "Gardas",
        "description": "Grok bot",
        "harness": "grok",
        "transport": "webhook",
        "servant": "Gardas",
        "endpoint": f"{remote_fleet.endpoint}/agents/Gardas",
    }
    status, card = request_json(
        remote_fleet.endpoint, "GET", "/agents/Gardas/.well-known/agent.json"
    )
    assert status == 200
    assert card["url"] == f"{remote_fleet.endpoint}/agents/Gardas"


def test_a_task_is_posted_to_the_webhook_and_completes_on_the_first_reply(
    remote_fleet,
):
    status, task = send_task(remote_fleet, "status of AP-1? — Gawain")
    assert status == 201
    assert task["state"] == "working"
    (delivery,) = remote_fleet.webhook.deliveries
    assert delivery.path == WEBHOOK_PATH
    assert delivery.headers["X-Gardas-Secret"] == WEBHOOK_SECRET
    payload = delivery.payload
    assert payload["kind"] == "task"
    assert payload["taskId"] == task["id"]
    assert payload["sender"] == "Gawain"
    assert payload["message"] == "status of AP-1? — Gawain"
    assert payload["machine"] == {"hostname": "test-host"}
    assert payload["reply"]["url"] == (
        f"{remote_fleet.endpoint}/agents/Gardas/tasks/{task['id']}/reply"
    )
    status, answered = reply(remote_fleet, task["id"], {"output": "AP-1 is done"})
    assert status == 200
    assert answered["state"] == "completed"
    assert read_task(remote_fleet, task["id"])["output"] == "AP-1 is done"
    status, conflict = reply(remote_fleet, task["id"], {"output": "again"})
    assert status == 409
    assert conflict == {"error": "task_already_finished", "state": "completed"}


def test_a_reply_that_arrives_before_the_webhook_answers_still_completes_the_task(
    remote_fleet,
):
    remote_fleet.webhook.on_delivery = lambda payload: reply(
        remote_fleet, payload["taskId"], {"output": "instant"}
    )
    status, task = send_task(remote_fleet, "quick one — Gawain")
    assert status == 201
    assert task["state"] == "completed"
    assert task["output"] == "instant"


def test_a_failed_reply_fails_the_task_with_the_peer_output(remote_fleet):
    _, task = send_task(remote_fleet, "impossible — Gawain")
    status, answered = reply(
        remote_fleet, task["id"], {"output": "cannot reach Jira", "state": "failed"}
    )
    assert status == 200
    assert answered["state"] == "failed"
    assert answered["output"] == "cannot reach Jira"
    assert answered["errorMessage"] == "Gardas reported failure"


def test_invalid_replies_leave_the_task_working(remote_fleet):
    _, task = send_task(remote_fleet, "work — Gawain")
    assert reply(remote_fleet, task["id"], {"state": "completed"})[0] == 400
    assert reply(remote_fleet, task["id"], {"output": "x", "state": "done"})[0] == 400
    assert reply(remote_fleet, "missing-task", {"output": "x"})[0] == 404
    assert read_task(remote_fleet, task["id"])["state"] == "working"


def test_remote_peers_hold_concurrent_tasks_independently(remote_fleet):
    first = send_task(remote_fleet, "first — Gawain")[1]
    second = send_task(remote_fleet, "second — Gawain")[1]
    assert first["state"] == second["state"] == "working"
    reply(remote_fleet, second["id"], {"output": "two"})
    assert read_task(remote_fleet, first["id"])["state"] == "working"
    assert read_task(remote_fleet, second["id"])["output"] == "two"


def test_cancel_finishes_the_task_and_refuses_a_late_reply(remote_fleet):
    _, task = send_task(remote_fleet, "long job — Gawain")
    status, canceled = request_json(
        remote_fleet.endpoint, "POST", f"/agents/Gardas/tasks/{task['id']}/cancel"
    )
    assert status == 200
    assert canceled["state"] == "canceled"
    assert reply(remote_fleet, task["id"], {"output": "late"})[0] == 409


def test_an_unanswered_task_fails_once_its_reply_window_closes(remote_fleet):
    remote_fleet.declare(remote_fleet.gardas_entry(replyTimeoutSeconds=0.2))
    _, task = send_task(remote_fleet, "anyone there? — Gawain")
    remote_fleet.observe()
    assert read_task(remote_fleet, task["id"])["state"] == "working"
    time.sleep(0.3)
    remote_fleet.observe()
    expired = read_task(remote_fleet, task["id"])
    assert expired["state"] == "failed"
    assert expired["errorMessage"] == "Gardas did not reply within 0.2s"
    assert reply(remote_fleet, task["id"], {"output": "too late"})[0] == 409


def test_a_herdr_peer_refuses_the_reply_endpoint(remote_fleet):
    status, refusal = reply(remote_fleet, "any-task", {"output": "x"}, peer="Gawain")
    assert status == 409
    assert refusal == {"error": "pane_tasks_complete_from_observed_turns"}


def post_reply_announcing_more_than_it_sends(fleet, task_id, announced_bytes):
    endpoint = urllib.parse.urlsplit(fleet.endpoint)
    with socket.create_connection(
        (endpoint.hostname, endpoint.port), timeout=10
    ) as peer:
        peer.sendall(
            f"POST /agents/Gardas/tasks/{task_id}/reply HTTP/1.1\r\n"
            f"Host: {endpoint.netloc}\r\n"
            "Content-Type: application/json\r\n"
            f"Content-Length: {announced_bytes}\r\n\r\n"
            '{"output": "x"'.encode("utf-8")
        )
        response = http.client.HTTPResponse(peer)
        response.begin()
        return response.status, json.loads(response.read())


def test_an_oversized_reply_request_is_refused_before_its_body_is_read(remote_fleet):
    _, task = send_task(remote_fleet, "work — Gawain")
    status, refusal = post_reply_announcing_more_than_it_sends(
        remote_fleet, task["id"], 2 * 1048576
    )
    assert status == 413
    assert refusal == {"error": "reply_request_too_large"}
    assert read_task(remote_fleet, task["id"])["state"] == "working"
