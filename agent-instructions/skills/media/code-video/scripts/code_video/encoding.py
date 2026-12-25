import json
import os
import re
import subprocess

TARGET_LOUDNESS = -14
TARGET_TRUE_PEAK = -1.5
COLOR_ARGUMENTS = [
    "-colorspace",
    "bt709",
    "-color_primaries",
    "bt709",
    "-color_trc",
    "bt709",
    "-color_range",
    "tv",
]


def run_ffmpeg(*arguments):
    finished = subprocess.run(
        [os.environ["CODE_VIDEO_FFMPEG"], "-hide_banner", "-nostdin", *arguments],
        capture_output=True,
        text=True,
    )
    if finished.returncode != 0:
        raise RuntimeError(f"ffmpeg failed: {finished.stderr[-1500:]}")
    return finished.stderr


def open_frame_sink(plan, *output_arguments):
    return subprocess.Popen(
        [
            os.environ["CODE_VIDEO_FFMPEG"],
            "-v",
            "error",
            "-y",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgba",
            "-s",
            f"{plan['width']}x{plan['height']}",
            "-r",
            str(plan["fps"]),
            "-i",
            "-",
            *output_arguments,
        ],
        stdin=subprocess.PIPE,
    )


def video_arguments(path):
    return [
        "-vf",
        "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
        "-c:v",
        "libx264",
        "-preset",
        "slow",
        "-crf",
        "16",
        *COLOR_ARGUMENTS,
        str(path),
    ]


def sheet_arguments(path, columns, rows, cell_width):
    return [
        "-vf",
        f"scale={cell_width}:-2,tile={columns}x{rows}:padding=4",
        "-frames:v",
        "1",
        "-q:v",
        "3",
        str(path),
    ]


def measure_loudness(*input_arguments):
    target = f"loudnorm=I={TARGET_LOUDNESS}:TP={TARGET_TRUE_PEAK}:LRA=11"
    report = run_ffmpeg(
        *input_arguments, "-vn", "-af", f"{target}:print_format=json", "-f", "null", "-"
    )
    return json.loads(re.search(r'\{[^{}]*"input_i"[^{}]*\}', report).group(0))


def score_input(score_path):
    return ["-f", "f32le", "-ar", "48000", "-ac", "2", "-i", str(score_path)]


def level_filter(score_path):
    measured = measure_loudness(*score_input(score_path))
    loudness = float(measured["input_i"])
    if loudness == float("-inf"):
        raise RuntimeError("The score is silent")
    ceiling = 10 ** (TARGET_TRUE_PEAK / 20)
    return (
        f"volume={TARGET_LOUDNESS - loudness:.3f}dB,aresample=192000,"
        f"alimiter=limit={ceiling:.4f}:attack=2:release=60:level=disabled,"
        "aresample=48000"
    )


def write_leveled_score(score_path, destination):
    run_ffmpeg(
        "-y",
        *score_input(score_path),
        "-af",
        level_filter(score_path),
        str(destination),
    )


def join_picture_and_score(picture, score_path, destination, start, seconds):
    run_ffmpeg(
        "-y",
        "-i",
        str(picture),
        *score_input(score_path),
        "-map",
        "0:v",
        "-map",
        "1:a",
        "-c:v",
        "copy",
        "-af",
        f"{level_filter(score_path)},atrim=start={start}:duration={seconds},"
        "asetpts=PTS-STARTPTS",
        "-c:a",
        "aac",
        "-b:a",
        "256k",
        "-movflags",
        "+faststart",
        str(destination),
    )
