import json

from remote_peer_daemon_requests import (
    WEBHOOK_SECRET,
    read_task,
    request_json,
    send_task,
)

BEARER_PREFIX = "Bearer "


def declare_bearer_delivery(fleet, prefix=BEARER_PREFIX):
    fleet.declare(
        fleet.gardas_entry(
            delivery={
                "type": "webhook",
                "urlFile": str(fleet.url_file),
                "secretFile": str(fleet.secret_file),
                "secretHeader": "Authorization",
                "secretPrefix": prefix,
            }
        )
    )


def everything_the_daemon_exposes(fleet, task_id):
    directory = request_json(fleet.endpoint, "GET", "/agents")[1]
    card = request_json(fleet.endpoint, "GET", "/agents/Gardas/.well-known/agent.json")[
        1
    ]
    exposed = [directory, card, read_task(fleet, task_id), *fleet.reports]
    return json.dumps(exposed)


def test_the_webhook_receives_the_prefixed_secret_from_a_raw_secret_file(
    remote_fleet,
):
    declare_bearer_delivery(remote_fleet)
    status, task = send_task(remote_fleet, "status of AP-1? — Gawain")
    assert status == 201
    (delivery,) = remote_fleet.webhook.deliveries
    assert delivery.headers["Authorization"] == f"Bearer {WEBHOOK_SECRET}"
    exposed = everything_the_daemon_exposes(remote_fleet, task["id"])
    assert WEBHOOK_SECRET not in exposed
    assert "Bearer" not in exposed


def test_a_refused_delivery_records_neither_the_prefix_nor_the_secret(
    remote_fleet,
):
    declare_bearer_delivery(remote_fleet)
    remote_fleet.webhook.status_code = 401
    status, task = send_task(remote_fleet, "status of AP-1? — Gawain")
    assert status == 502
    assert (
        task["errorMessage"] == "delivery to Gardas failed: webhook answered HTTP 401"
    )
    exposed = everything_the_daemon_exposes(remote_fleet, task["id"])
    assert WEBHOOK_SECRET not in exposed
    assert "Bearer" not in exposed


def test_an_unsafe_prefix_drops_the_peer_and_its_report_omits_the_prefix(
    remote_fleet,
):
    declare_bearer_delivery(remote_fleet, prefix="Bearer leaked\r\nX-Injected: 1 ")
    assert send_task(remote_fleet, "hello — Gawain")[0] == 404
    reports = "\n".join(remote_fleet.reports)
    assert "secretPrefix" in reports
    assert "leaked" not in reports
    assert "X-Injected" not in reports
    assert remote_fleet.webhook.deliveries == []
