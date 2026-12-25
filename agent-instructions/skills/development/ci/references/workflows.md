### Checking the file

Run `actionlint` and `zizmor --offline` on a changed workflow file; `ci-audit` lints the published ones. Fix what the
change introduces and report older findings without repairing them.

### Permissions and untrusted input

Set `permissions: contents: read` at the top and raise it only in the job that needs more. Pass a branch name, title or
comment to a script through `env`; `${{ }}` inside `run` executes it.

Never run a pull request's code under `pull_request_target`, which hands a stranger's code the repository's secrets. A
self-hosted machine must not serve pull requests of a public repository.

### Third-party actions

Pin each action outside the `actions` organization to a full commit with its version beside it, and read it before first
use. Prefer a command that also runs locally over an action that wraps it.

### Shape

Let each step call a script or build target that also runs on a developer's machine. Logic written in YAML can only be
debugged by pushing. Trigger `push` on the default branch only, plus `pull_request`, so a branch is not checked twice.

A required workflow skipped by a path filter stays pending and blocks the merge. End with one job that always runs and
fails unless every other job succeeded.

### Sharing

Share steps with a composite action and whole jobs with a reusable workflow. Share across repositories only when they
already run the same steps for the same reason, because one mistake then breaks them all.

### Public repositories

Workflow files, logs and artifacts of a public repository are public. Keep private repository names, hostnames and
internal addresses out of them.
