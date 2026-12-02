import dataclasses
import datetime
import shlex

WEBHOOK_PROTOCOL = "clawde-a2a-webhook"
WEBHOOK_PROTOCOL_VERSION = 1
REPLY_STATES = ("completed", "failed")
SIGNATURE_SEPARATOR = " — "


@dataclasses.dataclass(frozen=True)
class WebhookMessage:
    kind: str
    peer_name: str
    task_id: str | None
    notification_id: str | None
    sender: str | None
    message: str
    created_at_epoch_seconds: float
    expires_at_epoch_seconds: float | None


@dataclasses.dataclass(frozen=True)
class WebhookOrigin:
    hostname: str
    daemon_base_url: str


def sender_signed_into(signed_text: str) -> str | None:
    _, separator, signature = signed_text.rstrip().rpartition(SIGNATURE_SEPARATOR)
    sender = signature.strip()
    if not separator or not sender or "\n" in sender or "\r" in sender:
        return None
    return sender


def iso_timestamp(epoch_seconds: float) -> str:
    return (
        datetime.datetime.fromtimestamp(epoch_seconds, datetime.timezone.utc)
        .isoformat(timespec="seconds")
        .replace("+00:00", "Z")
    )


def reply_url(origin: WebhookOrigin, peer_name: str, task_id: str) -> str:
    return f"{origin.daemon_base_url}/agents/{peer_name}/tasks/{task_id}/reply"


def reply_instruction(origin: WebhookOrigin, peer_name: str, task_id: str) -> dict:
    url = reply_url(origin, peer_name, task_id)
    return {
        "host": origin.hostname,
        "method": "POST",
        "url": url,
        "contentType": "application/json",
        "body": {"output": "<your answer>", "state": "completed"},
        "allowedStates": list(REPLY_STATES),
        "command": (
            "curl -fsS -X POST -H 'Content-Type: application/json' "
            f"--data-binary @- {shlex.quote(url)}"
        ),
        "commandInput": "the JSON body on standard input",
        "instructions": (
            f"Run the command on host {origin.hostname}; the daemon listens on "
            "loopback only. Reply once: the first reply finishes the task, later "
            "replies get 409. Use state failed to report that you cannot answer."
        ),
    }


def build_webhook_payload(message: WebhookMessage, origin: WebhookOrigin) -> dict:
    is_task = message.kind == "task"
    return {
        "protocol": WEBHOOK_PROTOCOL,
        "version": WEBHOOK_PROTOCOL_VERSION,
        "kind": message.kind,
        "peer": message.peer_name,
        "taskId": message.task_id,
        "notificationId": message.notification_id,
        "sender": message.sender,
        "message": message.message,
        "machine": {"hostname": origin.hostname},
        "daemon": {"baseUrl": origin.daemon_base_url},
        "createdAt": iso_timestamp(message.created_at_epoch_seconds),
        "expiresAt": iso_timestamp(message.expires_at_epoch_seconds)
        if message.expires_at_epoch_seconds is not None
        else None,
        "replyExpected": is_task,
        "reply": reply_instruction(origin, message.peer_name, message.task_id)
        if is_task
        else None,
    }
