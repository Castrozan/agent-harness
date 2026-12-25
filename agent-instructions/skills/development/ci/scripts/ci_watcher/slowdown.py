from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from statistics import median
import subprocess

from ci_audit.github import GitHubActions
from ci_audit.timings import seconds_between

SLOWDOWN_FACTOR = 2
SMALLEST_SLOWDOWN_SECONDS = 120
COMPARED_RUNS = 8
FEWEST_COMPARED_RUNS = 5
READ_TIMEOUT_SECONDS = 15
UNREADABLE = (RuntimeError, subprocess.TimeoutExpired)


def _working_seconds_by_job(jobs):
    return {
        job["name"]: seconds_between(job["started_at"], job["completed_at"]) or 0
        for job in jobs
        if job["conclusion"] == "success"
    }


def _usual_seconds_by_job(earlier_runs_jobs):
    earlier_seconds = defaultdict(list)
    for earlier_jobs in earlier_runs_jobs:
        for name, seconds in _working_seconds_by_job(earlier_jobs).items():
            earlier_seconds[name].append(seconds)
    return {
        name: median(samples)
        for name, samples in earlier_seconds.items()
        if len(samples) >= FEWEST_COMPARED_RUNS
    }


def _slowed_down(seconds, usual):
    return seconds >= max(usual * SLOWDOWN_FACTOR, usual + SMALLEST_SLOWDOWN_SECONDS)


def slower_jobs(jobs, earlier_runs_jobs):
    usual = _usual_seconds_by_job(earlier_runs_jobs)
    return [
        f"{name}: {seconds / 60:.1f} min, usually {usual[name] / 60:.1f}"
        for name, seconds in _working_seconds_by_job(jobs).items()
        if name in usual and _slowed_down(seconds, usual[name])
    ]


def slower_than_usual(repository, run_identifier):
    actions = GitHubActions(
        repository.hostname, repository.project, READ_TIMEOUT_SECONDS
    )

    def readable_jobs(run):
        try:
            return actions.jobs(run)
        except UNREADABLE:
            return []

    try:
        run = actions.run(run_identifier)
        successful_runs = actions.successful_runs(run["workflow_id"], run["event"])
    except UNREADABLE:
        return []
    earlier_runs = [
        earlier
        for earlier in successful_runs
        if earlier["run_number"] < run["run_number"]
    ][:COMPARED_RUNS]
    with ThreadPoolExecutor(COMPARED_RUNS + 1) as executor:
        jobs, *earlier_runs_jobs = executor.map(readable_jobs, [run, *earlier_runs])
    return slower_jobs(jobs, earlier_runs_jobs)
