import sys
import time

from . import claude_session
from .active_task_coordinator import ActiveTaskCoordinator
from .peer_mail_store import PeerNotification
from .peer_notification_mailbox import PeerNotificationMailbox

MAXIMUM_NOTIFICATION_BATCH_BYTES = 32768
SECONDS_BEFORE_AN_UNCERTAIN_DELIVERY_IS_SETTLED = 20.0


class PeerNotificationDelivery:
    def __init__(
        self, mailbox: PeerNotificationMailbox, coordinator: ActiveTaskCoordinator
    ) -> None:
        self._mailbox = mailbox
        self._coordinator = coordinator

    def flush_once(self) -> None:
        if not self._mailbox.read():
            return
        if self._coordinator.can_take_a_notification():
            self._settle_deliveries_that_were_cut_short()
            self._deliver(
                self._pending_batch(), self._coordinator.deliver_notification_if_idle
            )
            return
        reports = self._pending_batch(only_reports=True)
        if reports[0] and self._coordinator.can_take_a_notification(during_a_turn=True):
            self._deliver(reports, self._coordinator.deliver_notification_during_a_turn)

    def _deliver(self, batch_and_content: tuple, deliver_content) -> None:
        batch, content = batch_and_content
        identifiers = [notification.identifier for notification in batch]
        if not identifiers or not self._mailbox.claim(identifiers):
            return
        try:
            accepted = deliver_content(content)
        except Exception as error:
            print(
                f"notifications {identifiers} may not have arrived: {error!r}",
                file=sys.stderr,
                flush=True,
            )
            return
        if not accepted:
            self._mailbox.defer(batch)
            return
        for identifier in identifiers:
            self._mailbox.acknowledge(identifier)

    def _pending_batch(
        self, only_reports: bool = False
    ) -> tuple[list[PeerNotification], str]:
        batch = []
        content = ""
        pending = [
            notification
            for notification in self._mailbox.read()
            if notification.delivery_state == "pending"
            and (notification.reports_waiting_mail or not only_reports)
        ]
        for notification in pending:
            candidate = "\n\n".join(filter(None, (content, _as_typed(notification))))
            if len(candidate.encode("utf-8")) > MAXIMUM_NOTIFICATION_BATCH_BYTES:
                break
            batch.append(notification)
            content = candidate
        return batch, content

    def _settle_deliveries_that_were_cut_short(self) -> None:
        cut_short = [
            notification
            for notification in self._mailbox.read()
            if notification.typing_began_at_epoch_seconds is not None
            and time.time() - notification.typing_began_at_epoch_seconds
            >= SECONDS_BEFORE_AN_UNCERTAIN_DELIVERY_IS_SETTLED
        ]
        session_identifier = self._mailbox.recipient_session_id
        if not cut_short or not session_identifier:
            return
        prompts = claude_session.prompts_since(
            session_identifier,
            min(
                notification.typing_began_at_epoch_seconds for notification in cut_short
            ),
        )
        if prompts is None:
            return
        for notification in cut_short:
            if claude_session.without_spacing(_as_typed(notification)) in prompts:
                self._mailbox.acknowledge(notification.identifier)
            else:
                self._mailbox.return_what_never_arrived(notification.identifier)


def _as_typed(notification: PeerNotification) -> str:
    return f"From {notification.claimed_sender}:\n{notification.content}"
