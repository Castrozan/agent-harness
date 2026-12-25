import json
import math
import shutil
import tempfile
import time
from pathlib import Path

from encoding import (
    join_picture_and_score,
    open_frame_sink,
    sheet_arguments,
    video_arguments,
    write_leveled_score,
)
from inspection import inspect_film
from stage_browser import StageSession, play

STARTER_DIRECTORY = Path(__file__).resolve().parent.parent / "starter"


def print_result(**result):
    print(json.dumps(result, indent=2))


def frame_at(plan, seconds):
    return min(plan["totalFrames"] - 1, max(0, round(seconds * plan["fps"])))


def frame_range(plan, start, end):
    last = plan["duration"] if end is None else end
    return range(
        round(start * plan["fps"]), min(plan["totalFrames"], round(last * plan["fps"]))
    )


def sheet_frames(plan, options):
    if options.cuts:
        return [
            min(plan["totalFrames"] - 1, max(0, frame_at(plan, cut) + offset))
            for cut in plan["cuts"]
            for offset in range(-options.columns // 2, options.columns // 2)
        ]
    frames = frame_range(plan, options.start, options.end)
    count = min(options.count, len(frames))
    return [frames[index * len(frames) // count] for index in range(count)]


def create_project(options):
    options.project.mkdir(parents=True)
    for starter_file in STARTER_DIRECTORY.iterdir():
        shutil.copyfile(starter_file, options.project / starter_file.name)
    print_result(project=str(options.project.resolve()))


def draw_stills(options):
    options.out.mkdir(parents=True, exist_ok=True)
    session = StageSession(
        options.project,
        {"scale": options.scale, "samples": options.samples, "score": False},
        lambda plan: [frame_at(plan, seconds) for seconds in options.at],
        lambda plan: open_frame_sink(plan, str(options.out / "still-%03d.png")),
    )
    play(session)
    stills = [
        str((options.out / f"still-{index + 1:03d}.png").resolve())
        for index in range(len(options.at))
    ]
    print_result(stills=dict(zip(map(str, options.at), stills, strict=True)))


def draw_sheet(options):
    chosen = []

    def choose(plan):
        chosen.extend(sheet_frames(plan, options))
        return chosen

    def open_sink(plan):
        rows = math.ceil(len(chosen) / options.columns)
        return open_frame_sink(
            plan, *sheet_arguments(options.out, options.columns, rows, options.cell)
        )

    request = {"scale": options.scale, "samples": options.samples, "score": False}
    plan = play(StageSession(options.project, request, choose, open_sink))
    print_result(
        sheet=str(options.out.resolve()),
        columns=options.columns,
        seconds=[round(frame / plan["fps"], 3) for frame in chosen],
    )


def render_score(options):
    with tempfile.TemporaryDirectory(prefix="code-video-") as directory:
        score_path = Path(directory) / "score.f32"
        request = {"scale": 0.1, "samples": 1, "score": True}
        play(StageSession(options.project, request, lambda plan: [], None, score_path))
        write_leveled_score(score_path, options.out)
    print_result(score=str(options.out.resolve()))


def replace_score(options):
    plan_path = options.film.with_suffix(".json")
    drawn = json.loads(plan_path.read_text())
    with tempfile.TemporaryDirectory(
        prefix="code-video-", dir=options.film.parent
    ) as directory:
        score_path = Path(directory) / "score.f32"
        rescored = Path(directory) / options.film.name
        request = {"scale": 0.1, "samples": 1, "score": True}
        plan = play(
            StageSession(options.project, request, lambda plan: [], None, score_path)
        )
        if plan["totalFrames"] != drawn["totalFrames"]:
            raise RuntimeError("The film's length changed, so render it again")
        join_picture_and_score(options.film, score_path, rescored, 0, plan["duration"])
        rescored.replace(options.film)
    plan_path.write_text(json.dumps({**drawn, "hits": plan["hits"]}, indent=2))
    print_result(film=str(options.film.resolve()))


def render_film(options):
    started = time.monotonic()
    with tempfile.TemporaryDirectory(prefix="code-video-") as directory:
        score_path = Path(directory) / "score.f32"
        picture = Path(directory) / "picture.mp4"
        request = {"scale": options.scale, "samples": options.samples, "score": True}
        session = StageSession(
            options.project,
            request,
            lambda plan: list(frame_range(plan, options.start, options.end)),
            lambda plan: open_frame_sink(plan, *video_arguments(picture)),
            score_path,
        )
        plan = play(session)
        seconds = session.received / plan["fps"]
        join_picture_and_score(picture, score_path, options.out, options.start, seconds)
    complete = session.received == plan["totalFrames"]
    if complete:
        options.out.with_suffix(".json").write_text(json.dumps(plan, indent=2))
    print_result(
        film=str(options.out.resolve()),
        complete=complete,
        render_seconds=round(time.monotonic() - started, 1),
    )


def check_film(options):
    plan = json.loads(options.film.with_suffix(".json").read_text())
    report = inspect_film(options.film, plan)
    print_result(**report)
    return 1 if report["findings"] else 0
