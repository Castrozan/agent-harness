import sys
import threading
from pathlib import Path
from typing import Callable

from .configuration import (
    ConfigurationFileFingerprint,
    RemotePeerDeclaration,
    fingerprint_configuration_file,
    read_remote_peer_configuration,
)
from .peer_declaration_fields import RemotePeerConfigurationError
from .session import RemoteWebhookPeerSession
from .webhook_payload import WebhookOrigin


def report_to_standard_error(message: str) -> None:
    print(f"a2a remote peers: {message}", file=sys.stderr, flush=True)


class RemotePeerDirectory:
    def __init__(
        self,
        configuration_path: Path | None,
        origin: WebhookOrigin,
        report: Callable[[str], None] = report_to_standard_error,
    ) -> None:
        self._configuration_path = configuration_path
        self._origin = origin
        self._report = report
        self._sessions_by_peer_name: dict[str, RemoteWebhookPeerSession] = {}
        self._last_read_fingerprint: ConfigurationFileFingerprint | None = None
        self._lock = threading.Lock()

    def session_named(self, peer_name: str) -> RemoteWebhookPeerSession | None:
        with self._lock:
            return self._sessions_by_peer_name.get(peer_name)

    def every_session(self) -> list[RemoteWebhookPeerSession]:
        with self._lock:
            return list(self._sessions_by_peer_name.values())

    def refresh(self) -> None:
        if self._configuration_path is None:
            return
        try:
            self._reread_when_the_file_changed(self._configuration_path)
        except Exception as unexpected:
            self._report(
                "keeping the previous remote peers after an unexpected "
                f"{type(unexpected).__name__}"
            )

    def _reread_when_the_file_changed(self, configuration_path: Path) -> None:
        fingerprint = fingerprint_configuration_file(configuration_path)
        if fingerprint == self._last_read_fingerprint:
            return
        self._last_read_fingerprint = fingerprint
        try:
            configuration = read_remote_peer_configuration(configuration_path)
        except RemotePeerConfigurationError as rejection:
            self._report(f"keeping the previous remote peers: {rejection}")
            return
        for reason in configuration.rejected_entry_reasons:
            self._report(f"ignoring {reason}")
        self._apply(configuration.declarations)

    def _apply(self, declarations: tuple[RemotePeerDeclaration, ...]) -> None:
        declaration_by_peer_name = {
            declaration.name: declaration for declaration in declarations
        }
        with self._lock:
            retired_sessions = self._retire_undeclared_sessions(
                declaration_by_peer_name
            )
            for declaration in declaration_by_peer_name.values():
                self._declare_session(declaration)
        for session in retired_sessions:
            session.stop()

    def _retire_undeclared_sessions(
        self, declaration_by_peer_name: dict[str, RemotePeerDeclaration]
    ) -> list[RemoteWebhookPeerSession]:
        retired_peer_names = [
            peer_name
            for peer_name in self._sessions_by_peer_name
            if peer_name not in declaration_by_peer_name
        ]
        return [
            self._sessions_by_peer_name.pop(peer_name)
            for peer_name in retired_peer_names
        ]

    def _declare_session(self, declaration: RemotePeerDeclaration) -> None:
        existing_session = self._sessions_by_peer_name.get(declaration.name)
        if existing_session is None:
            self._sessions_by_peer_name[declaration.name] = RemoteWebhookPeerSession(
                declaration, self._origin
            )
        elif existing_session.declaration != declaration:
            existing_session.update_declaration(declaration)
