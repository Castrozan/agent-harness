from __future__ import annotations

import hashlib
import json
import os
import tempfile
from pathlib import Path

from .move_find import (
    Conversation,
    claude_project_name,
    existing_paths,
    pi_project_name,
)
from .move_opencode import RETIRED_SESSIONS, carry_opencode
from .move_place import MoveFailed, Place

PREFIX_DIGEST_SCRIPT = """
[ -e "$1" ] || { echo absent; exit; }
size=$(($(wc -c <"$1")))
if command -v sha256sum >/dev/null; then digest=$(sha256sum <"$1")
else digest=$(shasum -a 256 <"$1"); fi
echo "$size ${digest%% *}"
"""


def _destination_of(
    path: Path, conversation: Conversation, source: Place, place: Place, directory: str
) -> str:
    project = conversation.transcript.parent
    if path.is_relative_to(project) and conversation.program == "claude":
        folder = f".claude/projects/{claude_project_name(directory)}"
        return f"{place.home}/{folder}/{path.name}"
    if path.is_relative_to(project) and conversation.program == "pi":
        folder = f".pi/agent/sessions/{pi_project_name(directory)}"
        return f"{place.home}/{folder}/{path.name}"
    if path.is_relative_to(source.temporary_directory()):
        inside = path.relative_to(source.temporary_directory())
        if inside.parts[0] == project.name:
            inside = Path(claude_project_name(directory), *inside.parts[1:])
        return f"{place.temporary_directory()}/{inside}"
    return f"{place.home}/{path.relative_to(source.home)}"


def _digest(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def _content_for(conversation: Conversation, directory: str) -> bytes:
    content = conversation.transcript.read_bytes()
    if conversation.program != "pi":
        return content
    header, separator, rest = content.partition(b"\n")
    record = json.loads(header)
    record["cwd"] = directory
    return json.dumps(record, separators=(",", ":")).encode() + separator + rest


def _transcript_destination(
    conversation: Conversation, source: Place, place: Place, directory: str
) -> str | None:
    if conversation.transcript is None:
        return None
    destination = _destination_of(
        conversation.transcript, conversation, source, place, directory
    )
    if place.host is None and destination == str(conversation.transcript):
        return None
    return destination


def refuse_a_different_copy(
    conversation: Conversation, source: Place, place: Place, directory: str
) -> None:
    destination = _transcript_destination(conversation, source, place, directory)
    if destination is None:
        return
    answer = place.run(PREFIX_DIGEST_SCRIPT, destination).strip()
    if answer == "absent":
        return
    size, digest = answer.split(" ")
    if _digest(_content_for(conversation, directory)[: int(size)]) != digest:
        raise MoveFailed(
            f"{destination} on {place.host or 'this machine'} already continues this "
            "conversation differently, and moving would overwrite it"
        )


def _send_transcript(
    conversation: Conversation, source: Place, place: Place, directory: str
) -> None:
    destination = _transcript_destination(conversation, source, place, directory)
    if destination is None:
        return
    content = _content_for(conversation, directory)
    with tempfile.TemporaryDirectory() as folder:
        copy = Path(folder) / conversation.transcript.name
        copy.write_bytes(content)
        copy.chmod(0o600)
        place.send(folder, [copy.name], str(Path(destination).parent))
    answer = place.run(PREFIX_DIGEST_SCRIPT, destination).strip()
    if answer != f"{len(content)} {_digest(content)}":
        raise MoveFailed(f"{destination} did not arrive intact")


def carry_conversation(
    conversation: Conversation,
    source: Place,
    place: Place,
    directory: str,
    with_temporary: bool,
) -> list[str]:
    if conversation.program == "opencode":
        carry_opencode(conversation, source, place, directory)
        return []
    _send_transcript(conversation, source, place, directory)
    notes = []
    carried = list(conversation.files)
    if place.host is not None and with_temporary:
        carried += conversation.temporary
    for path in carried:
        destination = _destination_of(path, conversation, source, place, directory)
        if place.host is None and destination == str(path):
            continue
        complaint = place.send(
            str(path.parent), [path.name], str(Path(destination).parent)
        )
        if complaint and path not in conversation.temporary:
            raise MoveFailed(f"copying {path} failed: {complaint}")
        if complaint:
            notes.append(f"Part of {path} did not copy: {complaint.splitlines()[0]}")
    return notes


def command_after_move(
    command: list[str],
    conversation: Conversation,
    source: Place,
    place: Place,
    directory: str,
) -> list[str]:
    if conversation.program == "codex":
        folder = f'{json.dumps(directory)}={{trust_level="trusted"}}'
        trust = f"projects={{{folder}}}"
        return [*command, "-C", directory, "-c", trust]
    if conversation.program == "pi":
        moved = _destination_of(
            conversation.transcript, conversation, source, place, directory
        )
        return [
            moved if word == str(conversation.transcript) else word for word in command
        ]
    return command


def retire(
    conversation: Conversation, source: Place, place: Place, directory: str
) -> Path | None:
    if _transcript_destination(conversation, source, place, directory) is None:
        return None
    shelf = Path(source.home) / RETIRED_SESSIONS / conversation.identifier
    shelf.mkdir(parents=True, exist_ok=True)
    retired = [conversation.transcript]
    if conversation.program == "claude":
        retired += existing_paths([conversation.transcript.with_suffix("")])
    for path in retired:
        target = shelf / path.name
        if target.exists():
            target = shelf / f"{os.getpid()}-{path.name}"
        path.rename(target)
    return shelf
