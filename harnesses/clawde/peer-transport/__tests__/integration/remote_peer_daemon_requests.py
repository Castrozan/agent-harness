import json
import urllib.error
import urllib.request

WEBHOOK_SECRET = "s3cret-value-never-echoed"
WEBHOOK_PATH = "/hook/private-token-in-path"


def request_json(endpoint, method, path, document=None):
    body = None if document is None else json.dumps(document).encode("utf-8")
    request = urllib.request.Request(
        f"{endpoint}{path}",
        data=body,
        method=method,
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            return response.status, json.loads(response.read())
    except urllib.error.HTTPError as refusal:
        with refusal:
            return refusal.code, json.loads(refusal.read())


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
