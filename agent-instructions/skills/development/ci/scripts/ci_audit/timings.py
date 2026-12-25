from collections import Counter, defaultdict
from datetime import datetime
import re
from statistics import median

FINISHED = {"success", "failure", "timed_out"}
SETUP_STEP = re.compile(
    r"^(set up job|complete job|post )|checkout|setup-|install|cache|toolchain|determinate-nix",
    re.IGNORECASE,
)
HUNG_JOB_SECONDS = 5 * 3600


def seconds_between(start, end):
    if not start or not end:
        return None
    moments = [
        datetime.fromisoformat(value.replace("Z", "+00:00")) for value in (start, end)
    ]
    return (moments[1] - moments[0]).total_seconds()


def percentile(values, fraction):
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, int(fraction * len(ordered)))]


def may_have_lacked_a_machine(job):
    return job["conclusion"] in {"cancelled", "failure"} and not job["steps"]


def split_job(job):
    setup = working = 0
    for step in job["steps"]:
        spent = seconds_between(step.get("started_at"), step.get("completed_at")) or 0
        if SETUP_STEP.search(step["name"]):
            setup += spent
        else:
            working += spent
    waiting = seconds_between(job["created_at"], job["started_at"]) or 0
    return {"waiting": max(0, waiting), "setup": setup, "working": working}


def run_duration(run):
    if run["run_attempt"] != 1 or not run["jobs"]:
        return None
    ends = [job["completed_at"] for job in run["jobs"]]
    if not all(ends):
        return None
    return seconds_between(run["run_started_at"], max(ends))


def summarize_job(name, jobs):
    splits = [split_job(job) for job in jobs]
    slowest_steps = defaultdict(list)
    for job in jobs:
        for step in job["steps"]:
            slowest_steps[step["name"]].append(
                seconds_between(step.get("started_at"), step.get("completed_at")) or 0
            )
    step_name, step_times = max(
        slowest_steps.items(), key=lambda item: median(item[1]), default=("", [0])
    )
    return {
        "job": name,
        "samples": len(jobs),
        "failed": sum(job["conclusion"] != "success" for job in jobs),
        "seconds": {
            bucket: {
                "p50": round(median(split[bucket] for split in splits)),
                "p95": round(percentile([split[bucket] for split in splits], 0.95)),
            }
            for bucket in ("waiting", "setup", "working")
        },
        "slowest_step": {"name": step_name, "p50": round(median(step_times))},
    }


def ran_to_a_verdict(job):
    return bool(job["steps"]) and job["conclusion"] in FINISHED


def first_attempt_jobs(finished):
    first_attempts = [run for run in finished if run["run_attempt"] == 1]
    jobs = defaultdict(list)
    for run in first_attempts:
        for job in filter(ran_to_a_verdict, run["jobs"]):
            jobs[job["name"]].append(job)
    return jobs


def slowest_jobs_first(finished):
    return sorted(
        (
            summarize_job(name, samples)
            for name, samples in first_attempt_jobs(finished).items()
        ),
        key=lambda job: sum(part["p50"] for part in job["seconds"].values()),
        reverse=True,
    )


def run_seconds(finished):
    durations = [
        duration for duration in map(run_duration, finished) if duration is not None
    ]
    if not durations:
        return None
    return {
        "p50": round(median(durations)),
        "p95": round(percentile(durations, 0.95)),
    }


def ran_too_long(job):
    worked = seconds_between(job["started_at"], job["completed_at"]) or 0
    return worked >= HUNG_JOB_SECONDS


def summarize_workflow(path, runs, lacked_a_machine):
    finished = [run for run in runs if run["conclusion"] in FINISHED]
    conclusions = Counter(run["conclusion"] for run in runs)
    every_job = [job for run in runs for job in run["jobs"]]
    return {
        "workflow": path,
        "finished_runs": len(finished),
        "cancelled_runs": conclusions["cancelled"],
        "passed": conclusions["success"],
        "newest": max(run["created_at"] for run in runs),
        "oldest": min(run["created_at"] for run in runs),
        "run_seconds": run_seconds(finished),
        "jobs": slowest_jobs_first(finished),
        "never_got_a_machine": sum(
            may_have_lacked_a_machine(job) and lacked_a_machine(job["id"])
            for job in every_job
        ),
        "hung": [job["html_url"] for job in filter(ran_too_long, every_job)],
    }
