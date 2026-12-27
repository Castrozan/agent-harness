---
name: forge
description: Open, review and merge pull or merge requests on GitHub or GitLab.
---

### Operating

Resolve the repository from the branch's upstream remote, using `ssh -G` for host aliases, and pass it explicitly to
`gh` or `glab`, whose default can hit another repository or account. Follow that repository's template, branch rules and
approvals. Give every request an assignee. Reply inside the review thread, then read the published text back.

In Castrozan repositories, dotfiles included, merge as soon as the change is ready without waiting for CI; watch the run
in the background and fix a failure forward on the default branch.
