import argparse
from collections import Counter
import json
import sys

from ci_audit.failures import repeated_failures
from ci_audit.github import GitHubActions
from ci_audit.timings import summarize_workflow
from forge.repository import resolve_repository


def arguments():
    parser = argparse.ArgumentParser(
        prog="ci-audit",
        description="Measure a repository's GitHub Actions, read-only: where each job's time goes, which checks keep failing, and what the workflow linters find.",
    )
    parser.add_argument(
        "--repo", help="full Git URL; defaults to the current Git upstream"
    )
    parser.add_argument("--workflow", help="only this workflow file name")
    parser.add_argument("--branch", help="only runs on this branch")
    parser.add_argument(
        "--runs",
        type=int,
        default=40,
        choices=range(1, 101),
        metavar="1-100",
        help="completed runs read per workflow (default: 40)",
    )
    parser.add_argument(
        "--logs",
        type=int,
        default=5,
        help="newest red runs whose logs are read per workflow (default: 5)",
    )
    parser.add_argument("--json", action="store_true", help="print the full report")
    return parser.parse_args()


def audit(actions, options):
    paths = [
        path
        for path in actions.workflow_paths()
        if not options.workflow or path.endswith(f"/{options.workflow}")
    ]
    if not paths:
        raise ValueError("no active workflow matches")
    workflows = []
    for path in paths:
        runs = actions.completed_runs(path, options.runs, options.branch)
        if not runs:
            workflows.append({"workflow": path, "finished_runs": 0})
            continue
        summary = summarize_workflow(path, runs, actions.lacked_a_machine)
        summary["repeated"] = repeated_failures(runs, actions.job_log, options.logs)
        workflows.append(summary)
    return {
        "repository": actions.project,
        "workflows": workflows,
        "lint": actions.lint_workflows(paths),
    }


def minutes(seconds):
    return f"{seconds / 60:.1f}m" if seconds >= 60 else f"{seconds}s"


def describe_duration(duration):
    if not duration:
        return "no first attempt to time"
    return f"run p50 {minutes(duration['p50'])}, p95 {minutes(duration['p95'])}"


def describe_job(job):
    buckets = ", ".join(
        f"{name} {minutes(value['p50'])} (p95 {minutes(value['p95'])})"
        for name, value in job["seconds"].items()
    )
    step = job["slowest_step"]
    yield f"  {job['job']} [{job['samples']} runs, {job['failed']} red]: {buckets}"
    yield f"    slowest step: {step['name']} {minutes(step['p50'])}"


def describe_repeated_failures(repeated):
    for failure in repeated["failures"]:
        yield (
            f"  failed in {failure['runs']} of {repeated['red_runs_read']} red runs: "
            f"{failure['job']} | {failure['check']}"
        )


def describe_workflow(workflow):
    yield f"\n{workflow['workflow']}"
    if not workflow["finished_runs"]:
        yield "  no finished run"
        return
    yield (
        f"  {workflow['passed']}/{workflow['finished_runs']} passed, "
        f"{workflow['cancelled_runs']} cancelled, "
        f"{describe_duration(workflow['run_seconds'])} "
        f"({workflow['oldest']} to {workflow['newest']})"
    )
    for job in workflow["jobs"]:
        yield from describe_job(job)
    if workflow["never_got_a_machine"]:
        yield f"  jobs that never got a machine: {workflow['never_got_a_machine']}"
    for link in workflow["hung"]:
        yield f"  ran over 5 hours: {link}"
    yield from describe_repeated_failures(workflow["repeated"])


def describe_lint(findings):
    counted = Counter(
        (finding["tool"], finding["severity"], finding["message"])
        for finding in findings
    )
    yield f"\nWorkflow lint: {len(findings)} findings"
    for (tool, severity, message), count in counted.most_common(12):
        yield f"  {count}x {tool} {severity}: {message}"


def main():
    options = arguments()
    try:
        repository = resolve_repository(repository=options.repo)
        if repository.provider != "github":
            raise ValueError("ci-audit reads GitHub Actions only")
        report = audit(GitHubActions(repository.hostname, repository.project), options)
    except (OSError, ValueError, RuntimeError) as error:
        print(f"ci-audit: {error}", file=sys.stderr)
        return 2
    if options.json:
        print(json.dumps(report, indent=2))
        return 0
    print(report["repository"])
    for workflow in report["workflows"]:
        print("\n".join(describe_workflow(workflow)))
    print("\n".join(describe_lint(report["lint"])))
    return 0
