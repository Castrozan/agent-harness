from collections import Counter
import re

TERMINAL_STYLING = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")
FAILED_CHECK = [
    re.compile(r"\bFAILED (\S+::\S+)"),
    re.compile(r"\bnot ok \d+ (.{1,100})"),
    re.compile(r"\bFAIL \[[^]]*\](?: \([^)]*\))? (.{1,120})"),
    re.compile(r"^\S+ --- FAIL: (\S+)", re.MULTILINE),
    re.compile(r"\btest (\S+) \.\.\. FAILED"),
    re.compile(
        r"Cannot build '/nix/store/[a-z0-9]{32}-(.+?)\.drv'\.\n.*Reason: builder failed"
    ),
    re.compile(r"(\S+: not formatted)$", re.MULTILINE),
    re.compile(r"##\[error\](?!Process completed with exit code)(.{1,160})"),
]


def failed_checks(log):
    plain = TERMINAL_STYLING.sub("", log)
    return {
        match.strip() for pattern in FAILED_CHECK for match in pattern.findall(plain)
    }


def failed_step(job):
    return next(
        (step["name"] for step in job["steps"] if step["conclusion"] == "failure"),
        "no step ran",
    )


def job_failures(job, log):
    if log is None:
        return {f"log unreadable, failed step: {failed_step(job)}"}
    return failed_checks(log) or {f"step: {failed_step(job)}"}


def repeated_failures(runs, read_log, limit):
    counted = Counter()
    red_runs = [run for run in runs if run["conclusion"] == "failure"][:limit]
    for run in red_runs:
        seen = set()
        for job in run["jobs"]:
            if job["conclusion"] != "failure":
                continue
            checks = job_failures(job, read_log(job["id"]))
            seen |= {(job["name"], check) for check in checks}
        counted.update(seen)
    return {
        "red_runs_read": len(red_runs),
        "failures": [
            {"job": job, "check": check, "runs": count}
            for (job, check), count in counted.most_common(15)
        ],
    }
