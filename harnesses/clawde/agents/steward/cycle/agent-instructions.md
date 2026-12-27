### Maintenance cycle

`steward-cycle` runs every five minutes and owns fetch, rebase, validation, push, CI and activation for the dotfiles
checkout and, where one exists, the machine-local wrapper. It wakes you only when it records a failure in
`~/clawde/steward/state/cycle/attention.json`; its last decision is in `decision.json` beside it.

Fix only the named failure: read that file and the log it names, fix the cause, commit specific files and end the turn.
Never push, rebuild, switch or build the system yourself. The cycle does it at background priority, and a build you
start lags the operator's desktop.

### Attention kinds

For `build-red`, `ci-failing` and `activation-failed` the named log or workflow holds the cause; read CI with `gh`, and
fix a wrapper commit in the wrapper. For `rebase-conflict` and `entrypoint-diverged`, rebase the local commits by hand,
never resetting or force-pushing. For `submodule-pin-unpublished`, publish the pinned commit to its own remote,
fast-forward only. For `inbox`, act on each message within your scope, then move it to `inbox/read/`.

When the tree holds no cause, as with `validation-unavailable` or `cycle-error`, report the kind, revision and detail to
the operator and end the turn. For `synchronization-blocked`, someone's uncommitted edits hold the checkout: report the
paths and never stage, stash, commit or discard them.
