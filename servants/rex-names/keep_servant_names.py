from __future__ import annotations

import sys
import threading
import time

from catalog import select_servant_for_session
from interactive_session_detection import is_inside_a_clawde_agent_workspace
from servant_labels import (
    NamedTarget,
    is_default_label,
    label_with_servant,
    original_label,
    without_spinner,
)
from terminal_multiplexers.rex import command
from terminal_multiplexers.rex.block_cache import session_event_of
from terminal_multiplexers.rex.event_stream import RexEventStream
from terminal_multiplexers.rex.multiplexer import RexMultiplexer
from terminal_multiplexers.rex.session_view import (
    REX_TERMINAL_BLOCK_CREATOR,
    windows_of_session_view,
)
from terminal_multiplexers.rex.worn_names import read_worn_names, write_worn_names

BURST_SETTLE_SECONDS = 0.5
STRUCTURE_EVENT_TYPES = frozenset(
    {
        "session_created",
        "session_destroyed",
        "session_view_changed",
        "window_created",
        "window_closed",
        "window_label_changed",
        "block_created",
        "block_closed",
    }
)
PROGRAM_EVENT_NAMES = frozenset(
    {
        "process_changed",
        "program_resume_changed",
        "program_status_changed",
        "program_status_removed",
    }
)


class ServantNameKeeper:
    def __init__(self) -> None:
        self._something_changed = threading.Event()
        self._structure_is_stale = threading.Event()
        self._structure_is_stale.set()
        self._views: dict[str, dict] = {}
        self._titles: dict[str, str] = {}
        self._worn_names = read_worn_names()
        self._multiplexer = RexMultiplexer(self._followed_event_stream)

    def run(self) -> None:
        while True:
            self._something_changed.clear()
            self._name_everything()
            self._something_changed.wait()
            time.sleep(BURST_SETTLE_SECONDS)

    def _followed_event_stream(
        self, apply_event, mark_everything_stale
    ) -> RexEventStream:
        def on_event(event: dict) -> None:
            apply_event(event)
            self._notice(event)

        def on_connection_change() -> None:
            mark_everything_stale()
            self._titles.clear()
            self._structure_is_stale.set()
            self._something_changed.set()

        return RexEventStream(on_event, on_connection_change)

    def _notice(self, event: dict) -> None:
        session_event = session_event_of(event)
        if STRUCTURE_EVENT_TYPES & {event.get("type"), session_event.get("type")}:
            self._structure_is_stale.set()
            self._something_changed.set()
            return
        if session_event.get("type") != "block_event":
            return
        block_event = session_event.get("payload") or {}
        if block_event.get("name") in PROGRAM_EVENT_NAMES:
            self._something_changed.set()
        elif block_event.get("name") == "title_changed":
            self._remember_title(
                block_event.get("block_id"), block_event.get("payload") or {}
            )

    def _remember_title(self, block_id: str, payload: dict) -> None:
        title = without_spinner(payload.get("title") or "")
        if self._titles.get(block_id) != title:
            self._titles[block_id] = title
            self._something_changed.set()

    def _title(self, session_id: str, block_id: str) -> str:
        known_title = self._titles.get(block_id)
        if known_title is not None:
            return known_title
        answer = command.call_block_method(session_id, block_id, "title") or {}
        return self._titles.setdefault(
            block_id, without_spinner(answer.get("title") or "")
        )

    def _servants_by_block(self) -> dict[str, str]:
        return {
            pane.pane_id: select_servant_for_session(pane.session_identifier)["name"]
            for pane in self._multiplexer.discover_agent_panes()
            if pane.session_identifier
            and not is_inside_a_clawde_agent_workspace(pane.working_directory or "")
        }

    def _bring_views_up_to_date(self) -> bool:
        if not self._structure_is_stale.is_set():
            return True
        self._structure_is_stale.clear()
        views = {
            session_id: command.call_rex_api(
                "session.view", session_id, {"session_id": session_id}
            )
            for session_id in command.list_rex_session_ids() or []
        }
        if not views or None in views.values():
            self._structure_is_stale.set()
            return False
        self._views = views
        return True

    def _name_everything(self) -> None:
        servants_by_block = self._servants_by_block()
        if not self._bring_views_up_to_date():
            return
        targets = [
            target
            for session_id, view in self._views.items()
            for window in windows_of_session_view(view)
            for target in targets_in_window(session_id, window, servants_by_block)
        ]
        self._forget_closed_targets({target.target_id for target in targets})
        for target in targets:
            self._name_target(target)

    def _forget_closed_targets(self, living_target_ids: set[str]) -> None:
        living_names = {
            target_id: worn
            for target_id, worn in self._worn_names.items()
            if target_id in living_target_ids
        }
        if living_names != self._worn_names:
            self._worn_names = living_names
            write_worn_names(living_names)

    def _name_target(self, target: NamedTarget) -> None:
        original = original_label(target, self._worn_names)
        if target.servant is None:
            if target.label == original or self._relabel(target, original):
                self._record(target, None)
            return
        name = (
            self._title(target.session_id, target.title_block_id)
            if is_default_label(original)
            else original
        )
        shown = label_with_servant(name, target.servant)
        self._record(
            target, {"original": original, "servant": target.servant, "shown": shown}
        )
        if target.label != shown:
            self._relabel(target, shown)

    def _record(self, target: NamedTarget, worn: dict | None) -> None:
        if self._worn_names.get(target.target_id) == worn:
            return
        if worn is None:
            del self._worn_names[target.target_id]
        else:
            self._worn_names[target.target_id] = worn
        write_worn_names(self._worn_names)

    def _relabel(self, target: NamedTarget, label: str) -> bool:
        kind = "window" if target.is_window else "block"
        restores_the_default = target.is_window and is_default_label(label)
        answer = command.call_rex_api(
            f"session.set_{kind}_label",
            target.session_id,
            {
                "session_id": target.session_id,
                f"{kind}_id": target.target_id,
                "label": "" if restores_the_default else label,
            },
        )
        self._structure_is_stale.set()
        if answer is None:
            print(f"could not rename {target.target_id} to {label}", file=sys.stderr)
        return answer is not None


def targets_in_window(
    session_id: str, window: dict, servants_by_block: dict[str, str]
) -> list[NamedTarget]:
    blocks_by_layer_kind = [
        (layer.get("kind"), block)
        for layer in window.get("layers") or []
        for block in layer.get("blocks") or []
    ]
    panes = [
        block
        for layer_kind, block in blocks_by_layer_kind
        if layer_kind == "tiled" or block["block_id"] in servants_by_block
    ]
    targets = [
        NamedTarget(
            target_id=block["block_id"],
            session_id=session_id,
            is_window=False,
            label=block.get("label") or "",
            servant=servants_by_block.get(block["block_id"]),
            title_block_id=block["block_id"],
        )
        for _, block in blocks_by_layer_kind
        if block.get("creator_name") == REX_TERMINAL_BLOCK_CREATOR
    ]
    if panes:
        only_pane_id = panes[0]["block_id"]
        targets.append(
            NamedTarget(
                target_id=window["window_id"],
                session_id=session_id,
                is_window=True,
                label=window.get("label") or "",
                servant=servants_by_block.get(only_pane_id)
                if len(panes) == 1
                else None,
                title_block_id=only_pane_id,
            )
        )
    return targets


if __name__ == "__main__":
    ServantNameKeeper().run()
