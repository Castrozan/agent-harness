from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
import tempfile


class GitHubActions:
    def __init__(self, hostname, project, read_timeout=120):
        self.hostname = hostname
        self.project = project
        self.read_timeout = read_timeout

    def _read(self, path, *options):
        completed = subprocess.run(
            [
                "gh",
                "api",
                "--hostname",
                self.hostname,
                f"repos/{self.project}/{path}",
                *options,
            ],
            capture_output=True,
            text=True,
            timeout=self.read_timeout,
        )
        if completed.returncode:
            raise RuntimeError(f"gh could not read {path}: {completed.stderr.strip()}")
        return completed.stdout

    def workflow_paths(self):
        listing = json.loads(self._read("actions/workflows?per_page=100"))
        default_branch_files = {
            entry["path"]
            for entry in json.loads(self._read("contents/.github/workflows"))
        }
        return [
            workflow["path"]
            for workflow in listing["workflows"]
            if workflow["state"] == "active"
            and workflow["path"] in default_branch_files
        ]

    def completed_runs(self, workflow_path, count, branch=None):
        name = Path(workflow_path).name
        query = f"status=completed&per_page={count}"
        if branch:
            query += f"&branch={branch}"
        runs = json.loads(self._read(f"actions/workflows/{name}/runs?{query}"))
        with ThreadPoolExecutor(6) as executor:
            jobs = list(executor.map(self.jobs, runs["workflow_runs"]))
        return [
            {**run, "jobs": found}
            for run, found in zip(runs["workflow_runs"], jobs, strict=True)
        ]

    def run(self, run_identifier):
        return json.loads(self._read(f"actions/runs/{run_identifier}"))

    def successful_runs(self, workflow_identifier, event):
        query = f"status=success&event={event}&per_page=100"
        return json.loads(
            self._read(f"actions/workflows/{workflow_identifier}/runs?{query}")
        )["workflow_runs"]

    def jobs(self, run):
        path = f"actions/runs/{run['id']}/attempts/{run['run_attempt']}/jobs"
        return json.loads(self._read(f"{path}?per_page=100"))["jobs"]

    def job_log(self, job_id):
        try:
            return self._read(f"actions/jobs/{job_id}/logs", "--allow-escape-sequences")
        except RuntimeError:
            return None

    def lacked_a_machine(self, job_id):
        annotations = json.loads(self._read(f"check-runs/{job_id}/annotations"))
        return any(
            "was not acquired by Runner" in annotation["message"]
            for annotation in annotations
        )

    def lint_workflows(self, workflow_paths):
        with tempfile.TemporaryDirectory(prefix="ci-audit-") as directory:
            workflows = Path(directory) / ".github" / "workflows"
            workflows.mkdir(parents=True)
            for path in workflow_paths:
                source = self._read(
                    f"contents/{path}", "-H", "Accept: application/vnd.github.raw"
                )
                (workflows / Path(path).name).write_text(source)
            files = sorted(map(str, workflows.iterdir()))
            return _actionlint(files) + _zizmor(files)


def _actionlint(files):
    completed = subprocess.run(
        ["actionlint", "-format", "{{json .}}", *files],
        capture_output=True,
        text=True,
        timeout=120,
    )
    return [
        {
            "tool": "actionlint",
            "file": Path(finding["filepath"]).name,
            "line": finding["line"],
            "severity": "error",
            "message": finding["message"],
        }
        for finding in json.loads(completed.stdout or "[]") or []
    ]


def _zizmor(files):
    completed = subprocess.run(
        ["zizmor", "--offline", "--no-progress", "--format", "json", *files],
        capture_output=True,
        text=True,
        timeout=120,
    )
    findings = []
    for finding in json.loads(completed.stdout or "[]"):
        location = finding["locations"][0]
        findings.append(
            {
                "tool": "zizmor",
                "file": Path(
                    location["symbolic"]["key"]["Local"]["verbatim_path"]
                ).name,
                "line": location["concrete"]["location"]["start_point"]["row"] + 1,
                "severity": finding["determinations"]["severity"].lower(),
                "message": f"{finding['ident']}: {finding['desc']}",
            }
        )
    return findings
