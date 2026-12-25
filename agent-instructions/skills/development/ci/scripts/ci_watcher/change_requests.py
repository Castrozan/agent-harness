from dataclasses import dataclass, field
import subprocess

from forge.native import capture_json, gitlab_json, gitlab_pages, project_endpoint

GITLAB_STATUSES_THAT_SETTLE_ALONE = {
    "mergeable",
    "unchecked",
    "checking",
    "preparing",
    "approvals_syncing",
    "ci_must_pass",
    "ci_still_running",
}
GITHUB_STATUSES_THAT_SETTLE_ALONE = {"CLEAN", "HAS_HOOKS", "UNSTABLE", "UNKNOWN"}


@dataclass(frozen=True)
class Change:
    state: str
    head: str
    url: str
    target: str
    merge_status: str
    needs_a_person: bool
    merged_commit: str | None = None
    head_runs: list = field(default_factory=list)


class GitLabChanges:
    def __init__(self, repository, number):
        self.repository = repository
        self.endpoint = f"{project_endpoint(repository)}/merge_requests/{number}"

    def read(self):
        request = gitlab_json(self.repository, self.endpoint)
        pipeline = request.get("head_pipeline")
        status = request["detailed_merge_status"]
        return Change(
            state={"opened": "open", "locked": "open"}.get(
                request["state"], request["state"]
            ),
            head=request["sha"],
            url=request["web_url"],
            target=request["target_branch"],
            merge_status=status,
            needs_a_person=status not in GITLAB_STATUSES_THAT_SETTLE_ALONE,
            merged_commit=request.get("merge_commit_sha")
            or request.get("squash_commit_sha")
            or request["sha"],
            head_runs=[pipeline["id"]] if pipeline else [],
        )

    def runs_after_merge(self, change):
        return [
            pipeline["id"]
            for pipeline in gitlab_pages(
                self.repository,
                f"{project_endpoint(self.repository)}/pipelines"
                f"?sha={change.merged_commit}&ref={change.target}",
            )
        ][:1]

    def merge(self, change):
        capture_json(
            [
                "glab",
                "api",
                "--method",
                "PUT",
                f"{self.endpoint}/merge",
                "--hostname",
                self.repository.hostname,
                "--raw-field",
                f"sha={change.head}",
            ]
        )


class GitHubChanges:
    def __init__(self, repository, number):
        self.repository = repository
        self.target = [str(number), "--repo", repository.url]

    def _runs(self, commit):
        return [
            run["databaseId"]
            for run in capture_json(
                [
                    "gh",
                    "run",
                    "list",
                    "--repo",
                    self.repository.url,
                    "--commit",
                    commit,
                    "--json",
                    "databaseId",
                ]
            )
        ]

    def read(self):
        request = capture_json(
            [
                "gh",
                "pr",
                "view",
                *self.target,
                "--json",
                "state,headRefOid,baseRefName,url,mergeCommit,mergeStateStatus",
            ]
        )
        status = request["mergeStateStatus"]
        return Change(
            state=request["state"].lower(),
            head=request["headRefOid"],
            url=request["url"],
            target=request["baseRefName"],
            merge_status=status,
            needs_a_person=status not in GITHUB_STATUSES_THAT_SETTLE_ALONE,
            merged_commit=(request.get("mergeCommit") or {}).get("oid"),
            head_runs=self._runs(request["headRefOid"]),
        )

    def runs_after_merge(self, change):
        return self._runs(change.merged_commit)

    def merge(self, change):
        subprocess.run(
            [
                "gh",
                "pr",
                "merge",
                *self.target,
                "--merge",
                "--match-head-commit",
                change.head,
            ],
            capture_output=True,
            text=True,
            timeout=60,
            check=True,
        )
