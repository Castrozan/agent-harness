import dataclasses
import json
import os
import sys
import threading
from pathlib import Path


@dataclasses.dataclass(frozen=True)
class PeerNotification:
    identifier: str
    recipient_pane_id: str
    claimed_sender: str
    content: str
    created_at_epoch_seconds: float
    delivery_state: str = "pending"
    recipient_name: str | None = None
    recipient_session_id: str | None = None
    sender_pane_id: str | None = None
    sender_session_id: str | None = None
    typing_began_at_epoch_seconds: float | None = None
    sender_knows_it_waits: bool = False
    reports_waiting_mail: bool = False

    def to_json_serializable_dict(self) -> dict:
        return {
            "id": self.identifier,
            "recipientPaneId": self.recipient_pane_id,
            "claimedSender": self.claimed_sender,
            "content": self.content,
            "createdAt": self.created_at_epoch_seconds,
            "deliveryState": self.delivery_state,
        }


def default_mail_directory() -> Path:
    state_home = os.environ.get("XDG_STATE_HOME") or Path.home() / ".local" / "state"
    return Path(state_home) / "a2a" / "mail"


class PeerMailStore:
    def __init__(self, directory: Path | None = None) -> None:
        self._directory = directory
        self._lock = threading.RLock()
        self._notifications_by_identifier: dict[str, PeerNotification] = {}
        if directory is not None:
            directory.mkdir(mode=0o700, parents=True, exist_ok=True)
            self._load_what_an_earlier_daemon_left()

    def every_notification(self) -> list[PeerNotification]:
        with self._lock:
            return list(self._notifications_by_identifier.values())

    def addressed_to(self, pane_id: str) -> list[PeerNotification]:
        return [
            notification
            for notification in self.every_notification()
            if notification.recipient_pane_id == pane_id
        ]

    def add_unless_full(self, notification: PeerNotification, capacity: int) -> bool:
        with self._lock:
            if len(self.addressed_to(notification.recipient_pane_id)) >= capacity:
                return False
            self._write(notification)
            return True

    def change(
        self, identifiers: list[str], *, from_state: str | None = None, **changes
    ) -> bool:
        with self._lock:
            notifications = [
                self._notifications_by_identifier.get(identifier)
                for identifier in identifiers
            ]
            if any(
                notification is None
                or from_state not in (None, notification.delivery_state)
                for notification in notifications
            ):
                return False
            for notification in notifications:
                self._write(dataclasses.replace(notification, **changes))
            return True

    def remove(self, identifier: str) -> None:
        with self._lock:
            if identifier not in self._notifications_by_identifier:
                return
            if self._directory is not None:
                self._path_of(identifier).unlink(missing_ok=True)
            del self._notifications_by_identifier[identifier]

    def follow_sessions_to_their_panes(
        self, pane_ids_by_session_id: dict[str, str], live_pane_ids: set[str]
    ) -> None:
        for notification in self.every_notification():
            pane_id = pane_ids_by_session_id.get(notification.recipient_session_id)
            if pane_id and notification.recipient_pane_id not in live_pane_ids:
                self.change([notification.identifier], recipient_pane_id=pane_id)

    def _write(self, notification: PeerNotification) -> None:
        if self._directory is not None:
            path = self._path_of(notification.identifier)
            unfinished_path = path.with_suffix(".unfinished")
            descriptor = os.open(
                unfinished_path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600
            )
            with os.fdopen(descriptor, "w") as file:
                json.dump(dataclasses.asdict(notification), file)
                file.flush()
                os.fsync(file.fileno())
            unfinished_path.replace(path)
        self._notifications_by_identifier[notification.identifier] = notification

    def _path_of(self, identifier: str) -> Path:
        return self._directory / f"{identifier}.json"

    def _load_what_an_earlier_daemon_left(self) -> None:
        found = []
        for path in self._directory.glob("*.json"):
            try:
                found.append(PeerNotification(**json.loads(path.read_text())))
            except (OSError, ValueError, TypeError) as error:
                print(f"unreadable mail kept at {path}: {error!r}", file=sys.stderr)
        found.sort(key=lambda notification: notification.created_at_epoch_seconds)
        for notification in found:
            self._notifications_by_identifier[notification.identifier] = notification
