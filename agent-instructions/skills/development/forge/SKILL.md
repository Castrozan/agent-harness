---
name: forge
description: Manage pull requests, merge requests, reviews and hosted CI using the repository's Git hosting provider.
---

### Repository context

For an implicit target, use the branch's upstream remote and resolve its URL with `git remote get-url`. Resolve SSH
host aliases with `ssh -G` when needed. Pass the resulting repository explicitly to `gh` or `glab`: the CLI default
may target another account. An unsupported host or authentication error leaves access unresolved.

### Native operations

Use the provider's native CLI and its API command for missing operations. Read installed command help before choosing
flags. Load provider-specific plugins only for a repository on that provider; take branch conventions, request templates
and required checks from the consuming workspace. GitHub calls a proposal a pull request; GitLab calls it a merge
request.

Open every proposal with an assignee; the `merge_request_assignee_guard` hook owns the rule and its denial has the fix.

### Review conversations

Reply within the existing review discussion and verify the complete published text. Preserve the workspace's approval
and merge gates regardless of the hosting provider. Authentication already supplied by the environment or machine
configuration needs no new login flow.

### Continuous integration

Use the [CI watcher](../ci/references/watching.md) for hosted verdicts and retained job evidence. A successful local
build, missing pipeline, CLI error or unfinished run does not establish remote success.

### Personal repositories

In the user's own repositories on the `Castrozan` GitHub account, the dotfiles included, merge a pull request as soon as
it is ready, without waiting for its CI. Keep watching that run in the background and fix a failure forward on the
default branch.
