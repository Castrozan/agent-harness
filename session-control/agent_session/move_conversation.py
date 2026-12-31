from __future__ import annotations

import hashlib
import json
import os
import re
import sqlite3
import subprocess
import tempfile
from contextlib import closing
from dataclasses import dataclass, field
from pathlib import Path

from .codex_command_line import codex_session_identifier_from_command_words
from .move_place import MoveFailed, Place

CLAUDE_LONGEST_PROJECT_NAME = 200
SESSION_OPTIONS = ("--resume", "--session", "--session-id", "-r", "-s")
RETIRED_SESSIONS = ".local/state/agent-session/moved"
PREFIX_DIGEST_SCRIPT = """
[ -e "$1" ] || { echo absent; exit; }
size=$(($(wc -c <"$1")))
if command -v sha256sum >/dev/null; then digest=$(sha256sum <"$1")
else digest=$(shasum -a 256 <"$1"); fi
echo "$size ${digest%% *}"
"""
OPENCODE_IMPORT_SCRIPT = """
set -e
exported=$1 directory=$2
shift 2
cd "$directory"
for session in "$@"; do
    opencode session import "$exported/$session.json"
    opencode api post "/api/session/$session/move" \\
        --data "$(printf '{"directory":"%s"}' "$directory")"
done
rm -r "$exported"
"""


@dataclass
class Conversation:
    program: str
    identifier: str
    transcript: Path | None = None
    files: list[Path] = field(default_factory=list)
    temporary: list[Path] = field(default_factory=list)


def identifier_in(program: str, command: list[str]) -> str:
    if program == "codex":
        identifier = codex_session_identifier_from_command_words(command)
    else:
        identifier = next(
            (
                following
                for word, following in zip(command, command[1:])
                if word in SESSION_OPTIONS
            ),
            None,
        )
    if not identifier:
        raise MoveFailed("Rex's resume command for this pane names no session")
    return identifier


def claude_project_name(directory: str) -> str:
    name = re.sub(r"[^A-Za-z0-9]", "-", directory)
    if len(name) > CLAUDE_LONGEST_PROJECT_NAME:
        raise MoveFailed(f"{directory} is too long for a Claude Code project folder")
    return name


def pi_project_name(directory: str) -> str:
    return f"--{directory.strip('/').replace('/', '-')}--"


def _existing(paths: list[Path]) -> list[Path]:
    return [path for path in paths if path.exists()]


def _claude_scratchpad(transcript: Path) -> Path | None:
    scratchpad = None
    with transcript.open(encoding="utf-8") as lines:
        for line in lines:
            if '"scratchpadDirectory"' not in line:
                continue
            attachment = json.loads(line).get("attachment")
            if isinstance(attachment, dict) and attachment.get("type") == "environment":
                scratchpad = attachment["snapshot"].get("scratchpadDirectory")
    return Path(scratchpad) if scratchpad else None


def _find_claude(identifier: str, directory: str, place: Place) -> Conversation:
    home = Path(place.home)
    projects = home / ".claude" / "projects"
    transcript = projects / claude_project_name(directory) / f"{identifier}.jsonl"
    if not transcript.exists():
        elsewhere = sorted(
            projects.glob(f"*/{identifier}.jsonl"),
            key=lambda path: path.stat().st_mtime,
        )
        if not elsewhere:
            raise MoveFailed(f"Claude Code has saved no transcript for {identifier}")
        transcript = elsewhere[-1]
    temporary_root = Path(place.temporary_directory())
    scratchpad = _claude_scratchpad(transcript)
    temporary = [temporary_root / transcript.parent.name / identifier]
    if scratchpad and scratchpad.is_relative_to(temporary_root):
        temporary.append(scratchpad)
    return Conversation(
        "claude",
        identifier,
        transcript,
        _existing(
            [
                transcript.with_suffix(""),
                home / ".claude/file-history" / identifier,
                home / ".claude/tasks" / identifier,
                home / ".local/state/wellkept" / f"{identifier}.md",
                home
                / ".local/state/agent-hooks/compaction-levels"
                / f"{identifier}.json",
            ]
        ),
        _existing(temporary),
    )


def _find_codex(identifier: str, place: Place) -> Conversation:
    transcript = None
    children = []
    sessions = Path(place.home) / ".codex" / "sessions"
    for rollout in sorted(sessions.rglob("rollout-*.jsonl")):
        if rollout.name.endswith(f"-{identifier}.jsonl"):
            transcript = rollout
            continue
        with rollout.open(encoding="utf-8") as lines:
            if identifier in lines.readline():
                children.append(rollout)
    if transcript is None:
        raise MoveFailed(f"Codex has saved no rollout for {identifier}")
    return Conversation("codex", identifier, transcript, children)


def _find_pi(identifier: str, place: Place) -> Conversation:
    if identifier.endswith(".jsonl"):
        return Conversation("pi", Path(identifier).stem, Path(identifier))
    sessions = Path(place.home) / ".pi/agent/sessions"
    found = sorted(sessions.glob(f"*/*_{identifier}*.jsonl"))
    if len(found) != 1:
        raise MoveFailed(f"Pi has {len(found)} saved sessions named {identifier}")
    return Conversation("pi", identifier, found[0])


def find_conversation(
    program: str, identifier: str, directory: str, place: Place
) -> Conversation:
    if program == "claude":
        return _find_claude(identifier, directory, place)
    if program == "codex":
        return _find_codex(identifier, place)
    if program == "pi":
        return _find_pi(identifier, place)
    if program == "opencode":
        return Conversation("opencode", identifier)
    raise MoveFailed(f"agent-session cannot move a {program} session")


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


def _opencode_family(identifier: str, home: str) -> list[str]:
    database = Path(home) / ".local/share/opencode/opencode.db"
    family = [identifier]
    with closing(sqlite3.connect(f"file:{database}?mode=ro", uri=True)) as connection:
        for parent in family:
            family += [
                row[0]
                for row in connection.execute(
                    "select id from session where parent_id = ?", (parent,)
                )
            ]
    return family


def _carry_opencode(
    conversation: Conversation, source: Place, place: Place, directory: str
) -> None:
    if place.host is None:
        source.run(
            'opencode api post "/api/session/$1/move" --data "$2"',
            conversation.identifier,
            json.dumps({"directory": directory}),
        )
        return
    family = _opencode_family(conversation.identifier, source.home)
    with tempfile.TemporaryDirectory(prefix="agent-session-move-") as folder:
        for session in family:
            with (Path(folder) / f"{session}.json").open("w") as exported:
                completed = subprocess.run(
                    ["opencode", "session", "export", session],
                    stdin=subprocess.DEVNULL,
                    stdout=exported,
                    stderr=subprocess.PIPE,
                    text=True,
                    check=False,
                )
            if completed.returncode != 0:
                raise MoveFailed(f"OpenCode export failed: {completed.stderr.strip()}")
        arrival = f"{place.home}/{RETIRED_SESSIONS}/{Path(folder).name}"
        complaint = place.send(folder, ["."], arrival)
        if complaint:
            raise MoveFailed(complaint)
        place.run(OPENCODE_IMPORT_SCRIPT, arrival, directory, *family)


def carry_conversation(
    conversation: Conversation,
    source: Place,
    place: Place,
    directory: str,
    with_temporary: bool,
) -> list[str]:
    if conversation.program == "opencode":
        _carry_opencode(conversation, source, place, directory)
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
        return [*command, "-C", directory]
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
        retired += _existing([conversation.transcript.with_suffix("")])
    for path in retired:
        target = shelf / path.name
        if target.exists():
            target = shelf / f"{os.getpid()}-{path.name}"
        path.rename(target)
    return shelf
