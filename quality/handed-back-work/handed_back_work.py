from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from collections import Counter
from datetime import UTC, datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from finished_turns import (  # noqa: E402
    FinishedTurn,
    turns_lucas_read_since,
)

RUBRIC_FILE = Path(__file__).resolve().parent / "rubric.txt"
VERDICTS_FILE = (
    Path(os.environ.get("XDG_STATE_HOME") or Path.home() / ".local" / "state")
    / "handed-back-work"
    / "verdicts.jsonl"
)
JUDGE = {"model": "claude-sonnet-5-6", "effort": "medium", "harness": "claude"}
TURNS_PER_JUDGE = 30
JUDGES_AT_ONCE = 8
JUDGES_PER_JOB = 64
MESSAGE_CHARACTERS = 1800
REPLY_CHARACTERS = 250
VERDICT_LINE = re.compile(
    r"^(\d+)[ .:]+([YX])\b[ \t]*(app|browser|shell)?[ \t]*(.*)$", re.MULTILINE
)


def known_verdicts() -> dict[str, dict]:
    if not VERDICTS_FILE.exists():
        return {}
    verdicts = map(json.loads, VERDICTS_FILE.read_text().splitlines())
    return {verdict["turn"]: verdict for verdict in verdicts}


def _batch_text(batch: list[FinishedTurn]) -> str:
    messages = (
        f'<message number="{number}">\n{turn.message[-MESSAGE_CHARACTERS:]}\n'
        f"<his_next>{(turn.reply or 'none')[:REPLY_CHARACTERS]}</his_next>\n</message>"
        for number, turn in enumerate(batch)
    )
    return RUBRIC_FILE.read_text() + "\n" + "\n".join(messages)


def _judge_job(batches: list[list[FinishedTurn]], directory: Path) -> list[dict]:
    tasks = []
    for number, batch in enumerate(batches):
        batch_file = directory / f"{number}.txt"
        batch_file.write_text(_batch_text(batch))
        tasks.append(
            f"Read the whole file {batch_file}, in further parts if it is cut short, and do "
            "what its first lines say. Your answer is only the lines it asks for."
        )
    request = directory / "request.json"
    request.write_text(
        json.dumps(
            {
                **JUDGE,
                "tasks": tasks,
                "parallel": JUDGES_AT_ONCE,
                "directory": str(directory),
            }
        )
    )
    finished = subprocess.run(
        ["agent-api", "run", "agent.swarm", "--input-file", str(request)],
        stdout=subprocess.PIPE,
        text=True,
    )
    answer = json.loads(finished.stdout)
    if finished.returncode or "output" not in answer:
        raise SystemExit(f"the judges did not run: {finished.stdout}")
    agents = {agent["task"]: agent.get("answer") or "" for agent in answer["output"]["agents"]}
    return [
        {
            "turn": batch[int(number)].identifier,
            "handed_back": letter == "Y",
            "tool": tool,
            "step": step.strip(),
        }
        for task, batch in zip(tasks, batches, strict=True)
        for number, letter, tool, step in VERDICT_LINE.findall(agents.get(task, ""))
        if int(number) < len(batch)
    ]


def judge(turns: list[FinishedTurn]) -> None:
    batches = [
        turns[start : start + TURNS_PER_JUDGE]
        for start in range(0, len(turns), TURNS_PER_JUDGE)
    ]
    VERDICTS_FILE.parent.mkdir(parents=True, exist_ok=True)
    for start in range(0, len(batches), JUDGES_PER_JOB):
        with tempfile.TemporaryDirectory(prefix="handed-back-work-") as directory:
            verdicts = _judge_job(
                batches[start : start + JUDGES_PER_JOB], Path(directory).resolve()
            )
        with VERDICTS_FILE.open("a") as verdicts_file:
            verdicts_file.writelines(
                json.dumps(verdict, ensure_ascii=False) + "\n" for verdict in verdicts
            )


def report(turns: list[FinishedTurn], listed: int) -> None:
    verdicts = known_verdicts()
    handed_back = [
        (turn, verdicts[turn.identifier])
        for turn in turns
        if verdicts.get(turn.identifier, {}).get("handed_back")
    ]
    unjudged = sum(
        turn.may_leave_work and turn.identifier not in verdicts for turn in turns
    )
    turns_by_day = Counter(turn.ended_at[:10] for turn in turns)
    handed_back_by_day = Counter(turn.ended_at[:10] for turn, _ in handed_back)
    print(f"{'day':<12}{'replies':>8}{'handed back':>13}{'per 100':>9}")
    for day, count in sorted(turns_by_day.items()):
        found = handed_back_by_day[day]
        print(f"{day:<12}{count:>8}{found:>13}{100 * found / count:>9.1f}")
    total = len(turns) or 1
    print(
        f"{'all':<12}{len(turns):>8}{len(handed_back):>13}"
        f"{100 * len(handed_back) / total:>9.1f}"
    )
    tools = Counter(verdict["tool"] or "unnamed" for _, verdict in handed_back)
    print("tool left unused:", ", ".join(f"{tool} {n}" for tool, n in tools.most_common()))
    if unjudged:
        print(f"{unjudged} replies got no verdict; run again to judge them")
    for turn, verdict in handed_back[-listed:] if listed else []:
        print(f"{turn.ended_at[:16]} {turn.session[:8]} {verdict['tool'] or '-':<8}{verdict['step']}")


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="handed-back-work",
        description="Count the replies that left Lucas a step or a test the agent could have "
        "done with its own tools, per day. Each reply is judged once by a Claude model "
        "and remembered, so a second run costs only the new ones.",
    )
    parser.add_argument("--days", type=int, default=7)
    parser.add_argument("--list", type=int, default=15, help="how many of the latest to show")
    parser.add_argument(
        "--no-judge", action="store_true", help="report only what is already judged"
    )
    arguments = parser.parse_args()
    turns = turns_lucas_read_since(datetime.now(UTC) - timedelta(days=arguments.days))
    if not arguments.no_judge:
        known = known_verdicts()
        unjudged = [
            turn
            for turn in turns
            if turn.may_leave_work and turn.identifier not in known
        ]
        print(f"judging {len(unjudged)} of {len(turns)} replies", file=sys.stderr)
        if unjudged:
            judge(unjudged)
    report(turns, arguments.list)


if __name__ == "__main__":
    main()
