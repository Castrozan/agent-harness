### A validation worker that runs in the tree it proves can void its own proof

A worker whose cwd is the checkout writes into the tree it is proving, so the build can succeed against a dirty tree
while exit stays 0. Read the dirty flag alongside the exit code. Open the worker log at an absolute path under the state
directory and chdir there before invoking the build, so a careless relative redirect lands outside the tree.

A 0-byte file at the repo root is untracked, so a porcelain status with `--untracked-files=no` passes; check untracked
files explicitly. Ordering protects cwd, not HEAD: a phase that resolves the flake from the checkout rather than a pinned
rev reads HEAD at eval time, so a commit landing mid-validation proves a different revision than the result file names.
Capture HEAD at worker start, compare at the end, and hold commits while such a phase is in flight.

### A process match that can match the matcher

Whether a pattern matched against process command lines self-matches depends on how the harness wrapped the command, so
it can match in one invocation and not the next. A kill then terminates your own shell instead of the worker, and a count
reads your own shell as a live worker, so a finished detached job looks still running. Write the bracket form,
`validate-runner[.]py`, and read the matched command line rather than the pid count.

### A check you have only seen pass is untested

An unconditional ok line prints beside the violation it should catch, and a checker pointed at a mistyped path reports a
silence that reads as clean. Make success conditional on finding zero violations, fail loudly on an unreadable target,
and prove the failure path once by tightening the threshold until it fires or aiming it at a nonexistent file.

### Which tree a prose edit lands in decides whether it owes an activation

Part of the instruction tree is materialized into the system closure and part is read from the checkout at runtime. The
skills tree ships in a closure, while the harness tree is reached by repo-relative path from an instruction file that is
itself in a closure, so it is read live. Editing `agent-harness/agent-instructions/skills/<skill>/references/knowledge.md`
therefore owes a switch, and editing `agent-harness/harnesses/<harness>/knowledge.md` does not.

Resolve the wrapper toplevel and compare against the running system rather than assuming a docs commit changes nothing.
Where a wrapper flake sits between repo and deploy, the toplevel a validation result records is the revision-pinned bare
build, a different derivation that never equals the running system. Pin the revision into the deployed flake instead:
`nix eval --override-input dotfiles <repo>?rev=<sha>` against the wrapper answers for any revision without moving the
checkout.

### The service cgroup is the whole shared server

The clawde unit's cgroup holds the shared multiplexer server and everything it hosts: the fleet, the steward, the human's
interactive session, and every command that session launches, a rebuild included. `/proc/self/cgroup` from an
interactive pane names the clawde unit. Any memory knob on that unit throttles the human, and a ceiling sized to the
fleet's resting set starves the rebuild that would deploy it. `MemoryHigh` alone relocates pages into swap rather than
reducing them. Size a ceiling as a runaway backstop above the resting set plus a concurrent build, never as a daily
throttle, and never add `MemorySwapMax` while swap is already full: it converts throttling into OOM kills.

### A quota-dead agent reads as healthy

When a model has exhausted its quota every layer reports fine. The supervisor finds a live wrapper, the watchdog finds a
pane at its idle prompt, the change gate keeps firing, and each heartbeat submits cleanly and dies inside the harness
with an empty assistant turn. The only tell is a banner in the pane's own status row (opencode parks behind a retry
countdown for days).

Before suspecting the supervisor, resume chain or heartbeat driver, read the pane wide enough to catch that row and
check the quota; a stack of submitted heartbeats with no replies is the signature. The row wraps mid-word at agent
widths (`esc interrupt` splits across lines), so any indicator matched against it must ignore whitespace.

### The CI sandbox lacks pgrep

The nix build sandbox provides no `pgrep` on either platform, so a test that shells out to it fails the flake check on
both runners. Stub it in the unit `conftest.py` as an autouse fixture exiting non-zero with no output, rather than
skipping the tests or reaching for the real binary.
