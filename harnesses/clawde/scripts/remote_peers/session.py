import time
import uuid

from ..agent_card import AgentCard, build_agent_card_from_environment
from ..peer_notification_mailbox import PeerNotificationInput
from ..task_store import TaskStore
from .configuration import RemotePeerDeclaration
from .task_coordinator import RemoteWebhookTaskCoordinator
from .webhook_delivery import WebhookDeliveryFailure, post_webhook_payload
from .webhook_payload import (
    WebhookMessage,
    WebhookOrigin,
    build_webhook_payload,
)


class RemoteWebhookPeerSession:
    transport = "webhook"

    def __init__(
        self, declaration: RemotePeerDeclaration, origin: WebhookOrigin
    ) -> None:
        self._origin = origin
        self.task_store = TaskStore()
        self.coordinator = RemoteWebhookTaskCoordinator(
            self.task_store, declaration, origin
        )
        self.update_declaration(declaration)

    @property
    def peer_name(self) -> str:
        return self.declaration.name

    def update_declaration(self, declaration: RemotePeerDeclaration) -> None:
        self.declaration = declaration
        self.coordinator.declaration = declaration
        self.agent_card: AgentCard = build_agent_card_from_environment(
            declaration.name,
            declaration.description,
            f"{self._origin.daemon_base_url}/agents/{declaration.name}",
        )

    def stop(self) -> None:
        self.coordinator.fail_every_unfinished_task(
            f"remote peer {self.peer_name} was removed from the configuration"
        )

    def observe_once(self) -> None:
        self.coordinator.expire_overdue_tasks()

    def to_registry_entry(self) -> dict:
        entry = {
            "name": self.peer_name,
            "description": self.declaration.description,
            "harness": self.declaration.harness,
            "transport": self.transport,
            "endpoint": self.agent_card.endpoint_url,
        }
        if self.declaration.servant:
            entry["servant"] = self.declaration.servant
        return entry

    def accept_notification(
        self, notification_input: PeerNotificationInput
    ) -> tuple[int, dict]:
        declaration = self.declaration
        notification_identifier = str(uuid.uuid4())
        created_at_epoch_seconds = time.time()
        message = WebhookMessage(
            kind="notification",
            peer_name=declaration.name,
            task_id=None,
            notification_id=notification_identifier,
            sender=notification_input.claimed_sender,
            message=notification_input.content,
            created_at_epoch_seconds=created_at_epoch_seconds,
            expires_at_epoch_seconds=None,
        )
        try:
            post_webhook_payload(
                declaration.delivery, build_webhook_payload(message, self._origin)
            )
        except WebhookDeliveryFailure as failure:
            return 502, {
                "error": "webhook_delivery_failed",
                "detail": f"delivery to {declaration.name} failed: {failure}",
            }
        return 202, {
            "id": notification_identifier,
            "recipient": declaration.name,
            "transport": self.transport,
            "claimedSender": notification_input.claimed_sender,
            "content": notification_input.content,
            "createdAt": created_at_epoch_seconds,
            "deliveryState": "delivered",
        }

    def notification_inbox(self) -> dict:
        return {
            "recipient": self.peer_name,
            "transport": self.transport,
            "messages": [],
        }

    def acknowledge_notification(self, notification_identifier: str) -> dict:
        return {
            "id": notification_identifier,
            "recipient": self.peer_name,
            "acknowledged": True,
        }

    def accept_task_reply(
        self, task_id: str, output: str, state: str
    ) -> tuple[int, dict]:
        return self.coordinator.accept_reply(task_id, output, state)
