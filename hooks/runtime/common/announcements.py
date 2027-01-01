from __future__ import annotations

import json
import os
import time

from hook_state_directory import hook_state_directory

MESSAGE_FILE_NAME = "message.json"
DELIVERED_DIRECTORY_NAME = "delivered"


def announcements_directory() -> str:
    return os.path.join(hook_state_directory(), "announcements")


def announcement_identifiers() -> list[str]:
    try:
        entries = os.listdir(announcements_directory())
    except FileNotFoundError:
        return []
    return sorted(entry for entry in entries if entry.isdigit())


def read_announcement(identifier: str) -> dict:
    path = os.path.join(announcements_directory(), identifier, MESSAGE_FILE_NAME)
    with open(path) as message_file:
        return json.load(message_file)


def claim_delivery(identifier: str, recipient: str) -> bool:
    marker = os.path.join(
        announcements_directory(), identifier, DELIVERED_DIRECTORY_NAME, recipient
    )
    try:
        os.close(os.open(marker, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600))
    except (FileExistsError, FileNotFoundError):
        return False
    return True


def undelivered_announcements(recipient: str) -> list[dict]:
    claimed = [
        read_announcement(identifier)
        for identifier in announcement_identifiers()
        if claim_delivery(identifier, recipient)
    ]
    return [message for message in claimed if message["expires_at"] > time.time()]
