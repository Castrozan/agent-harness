import threading
from concurrent.futures import ThreadPoolExecutor

from . import command
from .terminal_block import RexTerminalBlock, root_program_record
from .worn_names import name_without_servant, read_worn_names

ROOT_PROGRAM_RECORD_ID = ""
CONCURRENT_SESSION_READS = 4
CLIENT_LIFECYCLE_EVENT_TYPES = frozenset(
    {"client_joined", "client_left", "client_connected", "client_disconnected"}
)
TRACKED_BLOCK_EVENT_NAMES = frozenset(
    {
        "program_status_changed",
        "program_status_removed",
        "process_changed",
        "program_resume_changed",
    }
)


def session_event_of(event: dict) -> dict:
    payload = event.get("payload") or {}
    return payload.get("event") or {}


def is_a_subprogram_status_event(name: str, payload: dict) -> bool:
    if name == "program_status_removed":
        return ROOT_PROGRAM_RECORD_ID not in (payload.get("ids") or [])
    return name == "program_status_changed" and bool(payload.get("id"))


class RexTerminalBlockCache:
    def __init__(self) -> None:
        self._state_changed = threading.Condition()
        self._blocks_by_block_id: dict[str, RexTerminalBlock] = {}
        self._structure_is_stale = True
        self._every_block_is_stale = True
        self._stale_resume_block_ids: set[str] = set()
        self._block_ids_changed_before_being_known: set[str] = set()

    def every_block(self) -> list[RexTerminalBlock]:
        with self._state_changed:
            return list(self._blocks_by_block_id.values())

    def block(self, block_id: str) -> RexTerminalBlock | None:
        with self._state_changed:
            return self._blocks_by_block_id.get(block_id)

    def mark_everything_stale(self) -> None:
        with self._state_changed:
            self._structure_is_stale = True
            self._every_block_is_stale = True

    def apply_event(self, event: dict) -> None:
        session_event = session_event_of(event)
        event_types = {event.get("type"), session_event.get("type")}
        if event_types & CLIENT_LIFECYCLE_EVENT_TYPES:
            return
        if session_event.get("type") == "block_event":
            self._apply_block_event(session_event.get("payload") or {})
            return
        with self._state_changed:
            self._structure_is_stale = True

    def wait_for_program_state(
        self, block_id: str, accepted_states: frozenset[str], timeout_seconds: float
    ) -> bool:
        with self._state_changed:
            if self._state_changed.wait_for(
                lambda: self._program_state(block_id) in accepted_states,
                timeout=timeout_seconds,
            ):
                return True
        block = self.block(block_id)
        if block is None:
            return False
        program_record = self._read_program_record(block)
        with self._state_changed:
            block.program_record = program_record
            return self._program_state(block_id) in accepted_states

    def bring_up_to_date(self) -> None:
        with self._state_changed:
            structure_is_stale = self._structure_is_stale
            every_block_is_stale = self._every_block_is_stale
            stale_resume_block_ids = self._stale_resume_block_ids
            block_ids_needing_a_whole_read = self._block_ids_changed_before_being_known
            self._structure_is_stale = False
            self._every_block_is_stale = False
            self._stale_resume_block_ids = set()
            self._block_ids_changed_before_being_known = set()
        if structure_is_stale:
            self._reload_the_structure(
                every_block_is_stale, block_ids_needing_a_whole_read
            )
        for block_id in stale_resume_block_ids:
            block = self.block(block_id)
            if block is not None:
                resume_records = self._read_resume_records(block)
                with self._state_changed:
                    block.resume_records = resume_records

    def _program_state(self, block_id: str) -> str | None:
        block = self._blocks_by_block_id.get(block_id)
        return None if block is None else block.program_state()

    def _apply_block_event(self, block_event: dict) -> None:
        name = block_event.get("name")
        if name not in TRACKED_BLOCK_EVENT_NAMES:
            return
        payload = block_event.get("payload") or {}
        with self._state_changed:
            block = self._blocks_by_block_id.get(block_event.get("block_id"))
            if block is None:
                self._remember_a_block_changed_before_being_known(
                    block_event.get("block_id")
                )
                return
            if is_a_subprogram_status_event(name, payload):
                return
            self._update_block(block, name, payload)
            self._state_changed.notify_all()

    def _remember_a_block_changed_before_being_known(self, block_id: str) -> None:
        self._block_ids_changed_before_being_known.add(block_id)
        self._structure_is_stale = True

    def _update_block(self, block: RexTerminalBlock, name: str, payload: dict) -> None:
        if name == "program_status_changed":
            block.program_record = payload.get("record")
        elif name == "program_status_removed":
            block.program_record = None
        elif name == "process_changed":
            block.foreground_process = payload.get("foreground")
        else:
            self._stale_resume_block_ids.add(block.block_id)

    def _reload_the_structure(
        self, every_block_is_stale: bool, block_ids_needing_a_whole_read: set[str]
    ) -> None:
        session_ids = command.list_rex_session_ids()
        if session_ids is None:
            self._remember_the_unfinished_reload(
                every_block_is_stale, block_ids_needing_a_whole_read
            )
            return
        with ThreadPoolExecutor(CONCURRENT_SESSION_READS) as readers:
            snapshots = dict(
                zip(
                    session_ids,
                    readers.map(command.read_session_snapshot, session_ids),
                    strict=True,
                )
            )
        known_blocks = self._blocks_known_except(set())
        stale_block_ids = (
            set(known_blocks)
            if every_block_is_stale
            else block_ids_needing_a_whole_read
        )
        worn_names = read_worn_names()
        current_blocks = {}
        unread_block_ids = set()
        for session_id, snapshot in snapshots.items():
            if snapshot is None:
                kept = {
                    block_id: block
                    for block_id, block in known_blocks.items()
                    if block.session_id == session_id
                }
                current_blocks.update(kept)
                unread_block_ids |= stale_block_ids & set(kept)
                continue
            for block_snapshot in snapshot:
                block_id = block_snapshot["block_id"]
                block = known_blocks.get(block_id)
                is_new = block is None or block.session_id != session_id
                if is_new:
                    block = RexTerminalBlock(session_id, block_id, None)
                block.window_label = name_without_servant(
                    block_snapshot["window_id"],
                    block_snapshot.get("window_label"),
                    worn_names,
                )
                if (is_new or block_id in stale_block_ids) and not (
                    self._adopt_the_snapshot(block, block_snapshot)
                ):
                    unread_block_ids.add(block_id)
                current_blocks[block_id] = block
        with self._state_changed:
            self._blocks_by_block_id = current_blocks
            self._state_changed.notify_all()
        if unread_block_ids or None in snapshots.values():
            self._remember_the_unfinished_reload(False, unread_block_ids)

    def _remember_the_unfinished_reload(
        self, every_block_is_stale: bool, block_ids_needing_a_whole_read: set[str]
    ) -> None:
        with self._state_changed:
            self._structure_is_stale = True
            self._every_block_is_stale |= every_block_is_stale
            self._block_ids_changed_before_being_known |= block_ids_needing_a_whole_read

    @staticmethod
    def _adopt_the_snapshot(block: RexTerminalBlock, block_snapshot: dict) -> bool:
        if "program_status" in block_snapshot:
            block.program_record = root_program_record(block_snapshot["program_status"])
        if "process" in block_snapshot:
            block.foreground_process = block_snapshot["process"].get("foreground")
        if "program_resume_records" in block_snapshot:
            block.resume_records = (
                block_snapshot["program_resume_records"].get("records") or []
            )
        return {"program_status", "process", "program_resume_records"} <= set(
            block_snapshot
        )

    def _blocks_known_except(
        self, excluded_block_ids: set[str]
    ) -> dict[str, RexTerminalBlock]:
        with self._state_changed:
            return {
                block_id: block
                for block_id, block in self._blocks_by_block_id.items()
                if block_id not in excluded_block_ids
            }

    @staticmethod
    def _read_program_record(block: RexTerminalBlock) -> dict | None:
        return root_program_record(
            command.call_block_method(
                block.session_id, block.block_id, "program_status"
            )
        )

    @staticmethod
    def _read_resume_records(block: RexTerminalBlock) -> list[dict]:
        resume = command.call_block_method(
            block.session_id, block.block_id, "program_resume_records"
        )
        return (resume or {}).get("records") or []
