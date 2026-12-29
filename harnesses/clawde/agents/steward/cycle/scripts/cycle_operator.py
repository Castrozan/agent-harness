from pathlib import Path


def unread_local_messages(inbox_directory: Path) -> tuple[str, ...]:
    return tuple(str(message) for message in sorted(inbox_directory.glob("*.json")))
