import http.client
import json
import urllib.parse

LEAK_CANARY = "s3cret-value-never-echoed"
WEBHOOK_PATH = "/hook/private-token-in-path"


def request_json(endpoint, method, path, document=None):
    body = None if document is None else json.dumps(document).encode("utf-8")
    location = urllib.parse.urlsplit(endpoint)
    connection = http.client.HTTPConnection(
        location.hostname, location.port, timeout=10
    )
    try:
        connection.request(
            method,
            f"{location.path}{path}",
            body=body,
            headers={"Content-Type": "application/json"},
        )
        response = connection.getresponse()
        return response.status, json.loads(response.read())
    finally:
        connection.close()


def send_task(fleet, text, peer="Gardas"):
    return request_json(
        fleet.endpoint, "POST", f"/agents/{peer}/tasks/send", {"input": text}
    )


def reply(fleet, task_id, document, peer="Gardas"):
    return request_json(
        fleet.endpoint, "POST", f"/agents/{peer}/tasks/{task_id}/reply", document
    )


def read_task(fleet, task_id, peer="Gardas"):
    return request_json(fleet.endpoint, "GET", f"/agents/{peer}/tasks/{task_id}")[1]
