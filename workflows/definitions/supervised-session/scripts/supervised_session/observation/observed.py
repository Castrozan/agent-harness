import json
from dataclasses import dataclass
from pathlib import Path

from archon_runs import TERMINAL_STATUSES
from supervised_session.board import load_board, load_record
from supervised_session.observation.activity import (
    RUNNING,
    StepActivity,
    read_rows,
    step_activities,
)
from supervised_session.observation.liveness import activity_line


@dataclass(frozen=True)
class Observation:
    state_directory: Path
    record: dict
    board: dict | None
    phase: dict
    run: dict
    rows: list[dict]
    lanes: list[str]
    now: float
    owner_alive: bool | None

    @property
    def run_is_live(self) -> bool:
        return self.run["status"] not in TERMINAL_STATUSES

    @property
    def activities(self) -> list[StepActivity]:
        return step_activities(self.rows)

    def line_for(self, activity: StepActivity) -> str:
        return activity_line(activity, self.now, self.run_is_live, self.owner_alive)


def read_json_file(path: Path, default):
    return json.loads(path.read_text()) if path.exists() else default


def observe(
    state_directory: Path, run: dict, now: float, owner_alive: bool | None
) -> Observation:
    return Observation(
        state_directory=state_directory,
        record=load_record(state_directory),
        board=load_board(state_directory),
        phase=read_json_file(state_directory / "phase.json", {}),
        run=run,
        rows=read_rows(run.get("transcripts", [])),
        lanes=read_json_file(state_directory / "lanes.json", []),
        now=now,
        owner_alive=owner_alive,
    )


def running_activity_lines(observation: Observation) -> dict[str, str]:
    if not observation.run_is_live:
        return {}
    return {
        activity.step: observation.line_for(activity)
        for activity in observation.activities
        if activity.state == RUNNING
    }
