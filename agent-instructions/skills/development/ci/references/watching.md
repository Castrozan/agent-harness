### Whether to watch

A low-risk change's verdict does not matter: push, link the run and finish without watching. Low risk means passed local
checks already cover everything CI could fail on, or CI cannot be affected, and the change touches no auth, data, public
interface or release.

### Execution

Use `ci-watcher --help` for the runnable interface. Start one invocation for each required run through the harness's
background execution facility, then continue independent work or yield until completion. The watcher owns polling;
reading its log repeatedly recreates the model loop it replaces.

Pass the full repository URL when known. Numeric run identifiers are scoped to the provider and repository. For an
implicit target, use the upstream guidance in the [forge skill](../../forge/SKILL.md).

### Following a change

To carry a pull or merge request past its first run, start one background `change-watcher <number>` instead of a wait
per stage. It follows the request's runs, its merge and the merged commit's runs, and wakes you once: at the end, or at
the first point that needs a person. Pass `--merge` only when you are already authorized to merge that request.

### Result

Read the returned verdict and retained logs before deciding whether fixes are needed. A watcher error or timeout is not
a CI verdict. A completed run covers only that run and attempt; other required workflows retain their own verdicts.

### Slowdown

A passed GitHub run may carry `slower_than_usual`, which names each job that took at least twice its usual time. If
your change caused it, fix it per [speed](speed.md) or tell Lucas what the added time buys. Otherwise report it with the
cause `ci-audit` shows. The run still passed.

### Authority

Watching does not authorize rerunning, cancelling, or changing CI. Stopping the watcher leaves the remote run intact.
