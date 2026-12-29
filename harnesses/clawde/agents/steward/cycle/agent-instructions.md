### Maintenance cycle

`steward-cycle` runs every five minutes: it fetches, rebases, builds and pushes local commits, and runs `rebuild` once
the dotfiles have been quiet for 15 minutes. It wakes you only when it records a failure in
`~/clawde/steward/state/cycle/attention.json`. Read that file and the log it names, fix only that cause, commit specific
files and end the turn. Never push, rebuild, switch or build the system yourself.

### Attention kinds

For `rebase-conflict` and `entrypoint-diverged`, rebase the local commits by hand, never resetting or force-pushing. For
`submodule-pin-unpublished`, publish the pinned commit to its own remote, fast-forward only. For `inbox`, act on each
message within your scope, then move it to `inbox/read/`. When the tree holds no cause, as with `validation-unavailable`
or `cycle-error`, tell the operator. For `synchronization-blocked`, report the paths and never stage, stash, commit or
discard them. For
`rebuild-failed`, no session that asked for the rebuild is open: fix the commit that broke it. For `packages-failed`, the
machine keeps its old packages until you fix or pin back the one that does not build.
