import array
import json
import math
import os
import re
import subprocess

from encoding import measure_loudness, run_ffmpeg

SAMPLE_RATE = 48000
WINDOW_SECONDS = 0.04


def probe(path):
    finished = subprocess.run(
        [
            os.environ["CODE_VIDEO_FFPROBE"],
            "-v",
            "error",
            "-count_packets",
            "-show_entries",
            "stream=codec_type,width,height,r_frame_rate,nb_read_packets,duration",
            "-of",
            "json",
            str(path),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    return {
        stream["codec_type"]: stream
        for stream in json.loads(finished.stdout)["streams"]
    }


def read_mono(path):
    finished = subprocess.run(
        [
            os.environ["CODE_VIDEO_FFMPEG"],
            "-v",
            "error",
            "-i",
            str(path),
            "-vn",
            "-ac",
            "1",
            "-ar",
            str(SAMPLE_RATE),
            "-f",
            "f32le",
            "-",
        ],
        capture_output=True,
        check=True,
    )
    samples = array.array("f")
    samples.frombytes(finished.stdout[: len(finished.stdout) // 4 * 4])
    return samples


def level(samples, start, end):
    window = samples[max(0, int(start * SAMPLE_RATE)) : max(0, int(end * SAMPLE_RATE))]
    if not window:
        return -120.0
    power = sum(sample * sample for sample in window) / len(window)
    return 10 * math.log10(max(power, 1e-12))


def hit_rise(samples, hit):
    before = level(samples, hit - WINDOW_SECONDS, hit - 0.004)
    after = level(samples, hit - 0.004, hit + WINDOW_SECONDS)
    return round(after - before, 1)


def frame_similarity(path, first, second):
    report = run_ffmpeg(
        "-i",
        str(path),
        "-filter_complex",
        f"[0:v]split[a][b];[a]select=eq(n\\,{first}),setpts=0[x];"
        f"[b]select=eq(n\\,{second}),setpts=0[y];[x][y]ssim",
        "-frames:v",
        "1",
        "-f",
        "null",
        "-",
    )
    found = re.search(r"SSIM.*All:([0-9.]+)", report)
    if found is None:
        raise RuntimeError("ffmpeg reported no frame similarity")
    return float(found.group(1))


def spans(report, name):
    starts = re.findall(rf"{name}_start:\s*([0-9.]+)", report)
    durations = re.findall(rf"{name}_duration:\s*([0-9.]+)", report)
    return [
        {"start": float(start), "seconds": float(seconds)}
        for start, seconds in zip(starts, durations)
    ]


def inspect_film(path, plan):
    streams = probe(path)
    frame_count = int(streams["video"]["nb_read_packets"])
    picture = run_ffmpeg(
        "-i",
        str(path),
        "-an",
        "-vf",
        "blackdetect=d=0.2:pix_th=0.05,freezedetect=n=0.0005:d=0.4",
        "-f",
        "null",
        "-",
    )
    loudness = measure_loudness("-i", str(path))
    findings = []
    report = {
        "size": f"{streams['video']['width']}x{streams['video']['height']}",
        "frames": frame_count,
        "seconds": frame_count / plan["fps"],
        "black": spans(picture, "black"),
        "frozen": spans(picture, "lavfi.freezedetect.freeze"),
        "loudness_lufs": float(loudness["input_i"]),
        "true_peak_dbtp": float(loudness["input_tp"]),
        "findings": findings,
    }
    if frame_count != plan["totalFrames"]:
        findings.append(f"{frame_count} frames instead of {plan['totalFrames']}")
    if report["black"]:
        findings.append("Black stretches: keep only the deliberate ones")
    if report["frozen"]:
        findings.append("Frozen stretches: something should move")
    if report["true_peak_dbtp"] > -1:
        findings.append("The sound peaks above -1 dBTP")
    if abs(report["loudness_lufs"] + 14) > 2:
        findings.append("Loudness is more than 2 LU from -14 LUFS")
    samples = read_mono(path)
    report["hit_rise_db"] = {
        f"{hit:.3f}": hit_rise(samples, hit) for hit in plan["hits"]
    }
    weak = [hit for hit, rise in report["hit_rise_db"].items() if rise < 1]
    if weak:
        findings.append(f"No audible hit at {', '.join(weak)} s")
    if plan["loop"]:
        seam = frame_similarity(path, frame_count - 1, 0)
        neighbour = frame_similarity(path, 0, 1)
        report["loop"] = {"seam_ssim": seam, "neighbour_ssim": neighbour}
        if seam < neighbour - 0.05:
            findings.append("The last frame does not lead into the first")
    return report
