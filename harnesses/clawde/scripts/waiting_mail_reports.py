import time
from collections import defaultdict

from ..peer_mail_store import PeerMailStore, PeerNotification
from ..peer_notification_mailbox import PeerNotificationInput
from .registry import AttachedAgentRegistry
from .session import AttachedAgentSession

SECONDS_BEFORE_A_SENDER_IS_TOLD = 300.0
REPORTING_SENDER = "a2a"
QUOTED_CHARACTERS = 60


class WaitingMailReports:
    def __init__(self, registry: AttachedAgentRegistry, store: PeerMailStore) -> None:
        self._registry = registry
        self._store = store

    def tell_senders(self) -> None:
        overdue = [
            notification
            for notification in self._store.every_notification()
            if not notification.reports_waiting_mail
            and not notification.sender_knows_it_waits
            and time.time() - notification.created_at_epoch_seconds
            >= SECONDS_BEFORE_A_SENDER_IS_TOLD
        ]
        if not overdue:
            return
        attached = self._registry.every_attached_session()
        by_pane_id = {session.pane_id: session for session in attached}
        by_session_id = {
            session.session_identifier: session
            for session in attached
            if session.session_identifier
        }
        overdue_by_sender = defaultdict(list)
        for notification in overdue:
            sender = by_session_id.get(
                notification.sender_session_id
            ) or by_pane_id.get(notification.sender_pane_id)
            if sender and sender.pane_id != notification.recipient_pane_id:
                overdue_by_sender[sender.pane_id].append(notification)
        for pane_id, notifications in overdue_by_sender.items():
            self._tell(by_pane_id[pane_id], notifications, by_pane_id)

    def _tell(
        self,
        sender: AttachedAgentSession,
        notifications: list[PeerNotification],
        by_pane_id: dict[str, AttachedAgentSession],
    ) -> None:
        lines = [
            _describe(notification, by_pane_id.get(notification.recipient_pane_id))
            for notification in notifications
        ]
        status_code, _ = sender.accept_notification(
            PeerNotificationInput(
                REPORTING_SENDER,
                "Still waiting, no answer needed:\n"
                + "\n".join(lines)
                + "\n`a2a send` types into a running turn when it cannot wait.",
                reports_waiting_mail=True,
            )
        )
        if status_code == 202:
            self._store.change(
                [notification.identifier for notification in notifications],
                sender_knows_it_waits=True,
            )


def _describe(
    notification: PeerNotification, recipient: AttachedAgentSession | None
) -> str:
    minutes = int((time.time() - notification.created_at_epoch_seconds) // 60)
    name = recipient.peer_name if recipient else notification.recipient_name
    quoted = " ".join(notification.content.split())[:QUOTED_CHARACTERS]
    if notification.delivery_state == "uncertain":
        reason = "it was typed there, but nothing confirms that it arrived"
    elif recipient is None:
        reason = "that session has ended, and gets it if it comes back"
    else:
        reason = recipient.why_mail_waits()
    return f'- to {name}, {minutes} min, "{quoted}": {reason}.'
