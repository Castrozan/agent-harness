### Repo ci tooling

Use `gh` with the explicit `Castrozan/.dotfiles` repository or the GitHub repository of the affected submodule. Look
up runs for the full commit SHA and use the CI watcher skill to start a background watcher for each required run.
Inspect every job and require terminal success. Retry an empty run list after a push.

The integration and runtime tiers need the live machine, so a nightly 03:00 job owns them and no tick of yours ever runs
them; a red night is repo breakage you fix like a red CI. It reaches you as an inbox message from `nightly-deep-tiers`
carrying the verdict and the log path (`~/.local/state/dotfiles-nightly-tests/nightly-deep-test-tiers.log`). Read that
log, run the failing test files directly, fix and push when the cause is in the tree, and otherwise report the tier and
the failing test names to the human through notify. A passing night sends nothing.
