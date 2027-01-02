import dataclasses
import time
import uuid

from .peer_mail_store import PeerMailStore, PeerNotification

MAXIMUM_UNREAD_NOTIFICATION_COUNT = 64
MAXIMUM_NOTIFICATION_REQUEST_BYTES = 8192


@dataclasses.dataclass(frozen=True)
class PeerNotificationInput:
    claimed_sender: str
    content: str
    sender_pane_id: str | None = None
    sender_session_id: str | None = None
    reports_waiting_mail: bool = False


class PeerNotificationMailbox:
    def __init__(self, recipient_pane_id: str, store: PeerMailStore) -> None:
        self._recipient_pane_id = recipient_pane_id
        self._store = store
        self.recipient_name: str | None = None
        self.recipient_session_id: str | None = None

    def publish(
        self, notification_input: PeerNotificationInput
    ) -> PeerNotification | None:
        notification = PeerNotification(
            identifier=str(uuid.uuid4()),
            recipient_pane_id=self._recipient_pane_id,
            claimed_sender=notification_input.claimed_sender,
            content=notification_input.content,
            created_at_epoch_seconds=time.time(),
            recipient_name=self.recipient_name,
            recipient_session_id=self.recipient_session_id,
            sender_pane_id=notification_input.sender_pane_id,
            sender_session_id=notification_input.sender_session_id,
            reports_waiting_mail=notification_input.reports_waiting_mail,
        )
        if self._store.add_unless_full(notification, MAXIMUM_UNREAD_NOTIFICATION_COUNT):
            return notification
        return None

    def read(self) -> list[PeerNotification]:
        return self._store.addressed_to(self._recipient_pane_id)

    def acknowledge(self, notification_identifier: str) -> None:
        if any(
            notification.identifier == notification_identifier
            for notification in self.read()
        ):
            self._store.remove(notification_identifier)

    def claim(self, identifiers: list[str]) -> bool:
        return self._store.change(
            identifiers,
            from_state="pending",
            delivery_state="uncertain",
            typing_began_at_epoch_seconds=time.time(),
        )

    def defer(self, notifications: list[PeerNotification]) -> None:
        for notification in notifications:
            self._store.change(
                [notification.identifier],
                delivery_state="pending",
                typing_began_at_epoch_seconds=notification.typing_began_at_epoch_seconds,
            )

    def return_what_never_arrived(self, identifier: str) -> None:
        self._store.change(
            [identifier], from_state="uncertain", delivery_state="pending"
        )
