### A validation worker that runs in the tree it proves can void its own proof

A worker whose cwd is the checkout writes into the tree it is proving, and a redirect feeding a failing command still
leaves a file behind. The build then succeeds against a dirty tree and the proof is worthless while exit stays 0, so
read the dirty flag alongside the exit code. Open the worker log at an absolute path under the state directory, chdir
there, then invoke the build, so even a careless relative redirect lands outside the tree.

A 0-byte file at the repo root is untracked, so a porcelain status passes with `--untracked-files=no`; check untracked
files explicitly. Ordering protects cwd, not HEAD: a phase that resolves the flake from the checkout rather than a pinned
rev reads HEAD at eval time, so a commit landing mid-validation proves a different revision than the result file names.
Capture HEAD at worker start, compare at the end, and hold commits while such a phase is in flight.

### A process match that can match the matcher

A pattern matched against process command lines must not match the command doing the matching. Whether it does depends on
how the harness wrapped that command, so the same pattern can self-match in one invocation and not the next. The failure
is silent both ways: a kill terminates your own shell instead of the worker, and a count reads your own shell as a live
worker, so a finished detached job looks still running. Write the bracket form, `validate-runner[.]py`, which cannot
match itself, and read the matched command line rather than the pid count.

### A check you have only seen pass is untested

An unconditional ok line prints beside the violation it was meant to catch, and a checker pointed at a mistyped path
reports a silence that reads as clean. Make the success branch conditional on finding zero violations, fail loudly on an
unreadable target, and prove the failure path once by tightening the threshold until it fires or aiming it at a
nonexistent file.

### Which tree a prose edit lands in decides whether it owes an activation

A prose-only commit is not automatically activation-free. Part of the instruction tree is materialized into the system
closure and part is read from the checkout at runtime. The skills tree is symlinked in from home-manager files and ships
in a closure; the harness tree is reached by repo-relative path from an instruction file that is itself in a closure, so
its content is read live. Editing `agent-harness/agent-instructions/skills/<skill>/references/knowledge.md` therefore owes
a switch, and editing `agent-harness/harnesses/<harness>/knowledge.md` does not.

Resolve the wrapper toplevel and compare against the running system rather than assuming a docs commit changes nothing.
Do not use the toplevel a validation result records until you have checked that it is what deploys: where a wrapper flake
sits between repo and deploy, the validated path is the revision-pinned bare build, a different derivation that never
equals the running system. Pin the revision into the deployed flake instead, with
`nix eval --override-input dotfiles <repo>?rev=<sha>` against the wrapper, which answers for any revision without moving
the checkout.

### Pushing to a shared repo

The steward shares the same checkout but only keeps idle machines synced. Its cycle waits rather than rebase a checkout
under active work, so a diverged `main` mid-session is yours to consolidate. Committing on the shared `main` is the usual
path. Rebase onto `origin/main` there when its tree is clean, otherwise in your own worktree or a detached checkout,
resolve conflicts and submodule gitlinks yourself, re-run the required checks and fast-forward push. Never reset,
autostash or force-push the shared checkout, which moves peer work.

### The service cgroup is the whole shared server

The clawde unit's cgroup holds the shared multiplexer server and so everything that server hosts: the fleet, the steward,
the human's interactive session, and every command that session launches, a rebuild included. `/proc/self/cgroup` from an
interactive pane names the clawde unit. Any memory knob on that unit throttles the human. A ceiling sized to the fleet's
resting set starves the rebuild that would deploy it, and `MemoryHigh` alone relocates pages into swap rather than
reducing them, so a ceiling under the honest working set trades a RAM shortage for swap exhaustion. Size such a ceiling
as a runaway backstop above the resting set plus a concurrent build, never as a daily throttle, and never add
`MemorySwapMax` while swap is already full: it converts throttling into OOM kills.

### A quota-dead agent reads as healthy

An agent whose model exhausted its quota is the hardest failure to see, because every layer reports fine: the supervisor
finds a live wrapper, the watchdog finds a pane parked at its idle prompt, and the change gate keeps firing. Each
heartbeat submits cleanly and then dies inside the harness, leaving an empty assistant turn. The only tell is a banner in
the pane's own status row, and opencode parks behind a retry countdown for days rather than failing the turn. Before
suspecting the supervisor, the resume chain or the heartbeat driver, read the agent's pane wide enough to catch that row
and check the model's quota. A stack of submitted heartbeats with no replies under them is the signature. The row wraps
mid-word at the widths agents run at (a marker like `esc interrupt` splits across lines), so any indicator matched
against it must ignore whitespace.

### The CI sandbox lacks pgrep

The nix build sandbox provides no `pgrep` on either platform, so any test that shells out to it fails the flake check on
both runners. Stub it in the unit `conftest.py` as an autouse fixture exiting non-zero with no output, pgrep's genuine
no-match behavior, rather than skipping the tests or reaching for the real binary.
