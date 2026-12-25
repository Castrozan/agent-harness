### Waiting

Cancel superseded pull request runs with a concurrency group keyed on the branch. On the default branch, cancelling
leaves some commits without a verdict; do it only when nobody needs one per commit.

GitHub's Mac machines are scarce. GitHub cancels a job that never gets one, which looks like a failure but says nothing
about the code. Ask before moving a Mac job to Linux, naming what only the Mac proves.

When a push to the default branch keeps losing its Mac jobs this way, `mac-ci-fallback` retries them and then runs them
on Lucas's own Mac. It refuses pull requests, whose code he has not accepted.

### Setup

A pull request restores caches from its own branch and its base branch, never from a sibling, so let the default branch
save them. Key each cache on the lock file that defines it. The repository's cache space is capped and the least
recently used entries are evicted, so check current usage before adding a large one. Compare restore time with the build
it replaces.

### Compiling

Compile tests without release optimization unless a test needs it: link-time optimization of many test binaries can cost
far more than running them. Confirm another job still compiles the release profile.

`nix flake check` builds whatever no cache holds, so a small suite can hide a long package build. Find those derivations
in the log and ask the public cache for each. An override rebuilds a package the cache already has, so first prove the
override is still needed and drop it if not. Cache the built closure only for what remains.

### Duplicate work

Look for one suite in two jobs, `push` and `pull_request` both firing for one branch, and jobs that rebuild the same
output. Two runs of one suite can still differ in system, features or environment; compare those before calling them
duplicates.

Within a suite, build a binary or fixture once per test process instead of once per test. Share a worker between files
only where the harness already resets its state.

### Splitting and selecting

Move a slow step that nothing else in the longest job needs into its own parallel job. Split a suite only when its run
time dominates, because every shard pays the setup again. Balance shards by recorded times and prove that together they
ran every test.

On a pull request, run only the tests the change can reach. Do this only while the full suite still runs before or on
the default branch. List the files that trigger everything, then hide a real break from the selection and watch CI fail.

### More techniques

When this chapter does not cover the measured cause, search the [OpenClaw
playbook](https://starsling.dev/ci-playbooks/openclaw.md) for a technique with evidence. Ignore its offer of StarSling
runners, and treat its numbers as that project's.

### Keeping it fast

Set `timeout-minutes` on each job a little above its worst healthy time; without it a hung job holds a machine for
hours.
