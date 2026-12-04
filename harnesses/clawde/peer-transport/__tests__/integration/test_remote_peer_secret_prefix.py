import json

import pytest
from remote_peer_daemon_requests import (
    LEAK_CANARY,
    read_task,
    request_json,
    send_task,
)

BEARER_PREFIX = "Bearer "


def everything_the_daemon_exposes(fleet, task_id):
    directory = request_json(fleet.endpoint, "GET", "/agents")[1]
    card = request_json(fleet.endpoint, "GET", "/agents/Gardas/.well-known/agent.json")[
        1
    ]
    exposed = [directory, card, read_task(fleet, task_id), *fleet.reports]
    return json.dumps(exposed)


@pytest.mark.parametrize(
    ("webhook_status_code", "task_status", "error_message"),
    [
        (204, 201, None),
        (401, 502, "delivery to Gardas failed: webhook answered HTTP 401"),
    ],
)
def test_the_webhook_receives_the_prefixed_secret_and_the_daemon_never_exposes_either(
    remote_fleet, webhook_status_code, task_status, error_message
):
    remote_fleet.declare(
        remote_fleet.gardas_entry(
            delivery={
                "type": "webhook",
                "urlFile": str(remote_fleet.url_file),
                "secretFile": str(remote_fleet.secret_file),
                "secretHeader": "Authorization",
                "secretPrefix": BEARER_PREFIX,
            }
        )
    )
    remote_fleet.webhook.status_code = webhook_status_code
    status, task = send_task(remote_fleet, "status of AP-1? — Gawain")
    assert status == task_status
    assert task.get("errorMessage") == error_message
    (delivery,) = remote_fleet.webhook.deliveries
    assert delivery.headers["Authorization"] == f"{BEARER_PREFIX}{LEAK_CANARY}"
    exposed = everything_the_daemon_exposes(remote_fleet, task["id"])
    assert LEAK_CANARY not in exposed
    assert "Bearer" not in exposed
