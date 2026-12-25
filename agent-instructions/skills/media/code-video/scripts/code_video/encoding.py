import json
import os
import re
import subprocess
import tempfile
from pathlib import Path

TARGET_LOUDNESS = -14
TARGET_TRUE_PEAK = -1.5
TRUE_PEAK_TOLERANCE = 0.3
ENCODING_ATTEMPTS = 4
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

FFMPEG_TIMEOUT_SECONDS = 1800


def run_ffmpeg(*arguments):
    finished = subprocess.run(
        [os.environ["CODE_VIDEO_FFMPEG"], "-hide_banner", "-nostdin", *arguments],
        capture_output=True,
        text=True,
        timeout=FFMPEG_TIMEOUT_SECONDS,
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


def level_filter(score_path, true_peak=TARGET_TRUE_PEAK):
    measured = measure_loudness(*score_input(score_path))
    loudness = float(measured["input_i"])
    if loudness == float("-inf"):
        raise RuntimeError("The score is silent")
    ceiling = 10 ** (true_peak / 20)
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


def encode_score(score_path, destination, start, seconds):
    true_peak = TARGET_TRUE_PEAK
    for _ in range(ENCODING_ATTEMPTS):
        run_ffmpeg(
            "-y",
            *score_input(score_path),
            "-af",
            f"{level_filter(score_path, true_peak)},"
            f"atrim=start={start}:duration={seconds},asetpts=PTS-STARTPTS",
            "-c:a",
            "aac",
            "-b:a",
            "256k",
            str(destination),
        )
        encoded = float(measure_loudness("-i", str(destination))["input_tp"])
        if encoded <= TARGET_TRUE_PEAK + TRUE_PEAK_TOLERANCE:
            return
        true_peak -= encoded - TARGET_TRUE_PEAK


def join_picture_and_score(picture, score_path, destination, start, seconds):
    with tempfile.TemporaryDirectory(prefix="code-video-") as directory:
        encoded_score = Path(directory) / "score.m4a"
        encode_score(score_path, encoded_score, start, seconds)
        run_ffmpeg(
            "-y",
            "-i",
            str(picture),
            "-i",
            str(encoded_score),
            "-map",
            "0:v",
            "-map",
            "1:a",
            "-c",
            "copy",
            "-movflags",
            "+faststart",
            str(destination),
        )
