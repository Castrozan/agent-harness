import threading
import time
from typing import Callable

from ..task_store import Task, TaskStore
from .configuration import RemotePeerDeclaration
from .webhook_delivery import WebhookDeliveryFailure, post_webhook_payload
from .webhook_payload import (
    REPLY_STATES,
    WebhookMessage,
    WebhookOrigin,
    build_webhook_payload,
    sender_signed_into,
)


class RemoteWebhookTaskCoordinator:
    def __init__(
        self,
        task_store: TaskStore,
        declaration: RemotePeerDeclaration,
        origin: WebhookOrigin,
        clock: Callable[[], float] = time.time,
    ) -> None:
        self.declaration = declaration
        self._task_store = task_store
        self._origin = origin
        self._clock = clock
        self._reply_deadline_by_unfinished_task_id: dict[str, float] = {}
        self._lock = threading.Lock()

    def submit_new_task(self, input_text: str) -> Task:
        declaration = self.declaration
        task = self._task_store.create_task(input_text)
        reply_deadline = (
            task.created_at_epoch_seconds + declaration.reply_timeout_seconds
        )
        with self._lock:
            self._task_store.transition_task_state(task.id, "working")
            self._reply_deadline_by_unfinished_task_id[task.id] = reply_deadline
        message = WebhookMessage(
            kind="task",
            peer_name=declaration.name,
            task_id=task.id,
            notification_id=None,
            sender=sender_signed_into(input_text),
            message=input_text,
            created_at_epoch_seconds=task.created_at_epoch_seconds,
            expires_at_epoch_seconds=reply_deadline,
        )
        try:
            post_webhook_payload(
                declaration.delivery, build_webhook_payload(message, self._origin)
            )
        except WebhookDeliveryFailure as failure:
            error_message = f"delivery to {declaration.name} failed: {failure}"
            self._finish_if_unfinished(
                task.id,
                lambda: self._task_store.mark_task_failed_with_error_message(
                    task.id, error_message
                ),
            )
        return task

    def cancel_task(self, task_id: str) -> Task | None:
        task = self._task_store.get_task(task_id)
        if task is None:
            return None
        self._finish_if_unfinished(
            task_id, lambda: self._task_store.transition_task_state(task_id, "canceled")
        )
        return task

    def accept_reply(self, task_id: str, output: str, state: str) -> tuple[int, dict]:
        task = self._task_store.get_task(task_id)
        if task is None:
            return 404, {"error": "task_not_found"}
        if state not in REPLY_STATES:
            return 400, {"error": "invalid_reply_state", "allowed": list(REPLY_STATES)}
        if not self._finish_if_unfinished(
            task_id, lambda: self._record_reply(task_id, output, state)
        ):
            return 409, {"error": "task_already_finished", "state": task.state}
        return 200, task.to_json_serializable_dict()

    def expire_overdue_tasks(self) -> None:
        now = self._clock()
        with self._lock:
            overdue_task_ids = [
                task_id
                for task_id, deadline in self._reply_deadline_by_unfinished_task_id.items()
                if deadline <= now
            ]
        for task_id in overdue_task_ids:
            self._finish_if_unfinished(
                task_id,
                lambda task_id=task_id: (
                    self._task_store.mark_task_failed_with_error_message(
                        task_id,
                        f"{self.declaration.name} did not reply within "
                        f"{self.declaration.reply_timeout_seconds:g}s",
                    )
                ),
            )

    def fail_every_unfinished_task(self, reason: str) -> None:
        with self._lock:
            unfinished_task_ids = list(self._reply_deadline_by_unfinished_task_id)
        for task_id in unfinished_task_ids:
            self._finish_if_unfinished(
                task_id,
                lambda task_id=task_id: (
                    self._task_store.mark_task_failed_with_error_message(
                        task_id, reason
                    )
                ),
            )

    def _record_reply(self, task_id: str, output: str, state: str) -> None:
        self._task_store.append_task_output(task_id, output)
        if state == "completed":
            self._task_store.transition_task_state(task_id, "completed")
            return
        self._task_store.mark_task_failed_with_error_message(
            task_id, f"{self.declaration.name} reported failure"
        )

    def _finish_if_unfinished(self, task_id: str, finish: Callable[[], object]) -> bool:
        with self._lock:
            if self._reply_deadline_by_unfinished_task_id.pop(task_id, None) is None:
                return False
            finish()
            return True
