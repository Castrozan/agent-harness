### Sessions and restarts

A rebuild is not a live change. Wrappers read agent configuration when they restart, and the supervisor's restart spares
the multiplexer, wrappers, harnesses and the human's own session, so compare wrapper store paths and kill the stale
ones. A Codex resume keeps its old instructions and model: a personality change needs a fresh session. The id in
`~/clawde/session-ids/<agent>.json` is a launch request, and `/clear` or compaction mint others, so diagnose from the
transcript directory.

### Supervisor

It matches running `wrapper.py --agent-name X --config-file C` processes, never window names, and kills duplicates: a
shell command containing that text is killed too, so inspect from a script file. On herdr it must open the new tab
before closing the stale one, because closing a workspace's last tab is refused. Its reasons appear only in
`~/Library/Logs/clawde.err.log` or `journalctl --user -u clawde`.

`enable = false` removes an agent. `onDemand = true` only waits for `clawde start <agent>`, and vanishing after the idle
timeout is its lease ending, not a crash. A deleted agent with its own multiplexer session keeps running until killed.

### Channels

A harness without its own transport gets a bridge, a sidecar without a tab logging to
`~/clawde/sidecar-logs/<name>.log`. It reads the active harness per message, so `clawde harness <agent> <harness>` needs
no restart. A Discord agent that sends but never answers nearly always has an empty `access.json`. Two hosts on one bot
token collide. A strict MCP configuration silently drops the channel its plugin provides.

### Triggers

A `launchOnTrigger` agent runs one turn per gate edge, and exactly one component may consume that edge. The probe prints
the decision, not the state: any field the agent ignores fires it every tick. Work that waits for a long validation
needs a warm session instead.

### Health

An agent out of quota looks healthy: the wrapper runs, the pane idles, heartbeats are accepted. Trust what the harness
wrote: three empty ticks in `~/clawde/harness-productivity/<agent>.json`. Before restarting anything read the pane's
tail for a quota banner, ignoring whitespace. `harnessFallbackChain` overrides a manual pin and hands the agent back a
day later.

### Proving a deploy

Compare `/run/current-system` with the closure validation built, never commits or `/nix/var/nix/profiles/system`. Behind
a wrapper flake, pin the revision with `nix eval --override-input dotfiles <repo>?rev=<sha>`. A worker running in the
checkout dirties what it proves: log outside it and record HEAD at start and end. Write process patterns as `name[.]py`
so they do not match themselves.

The clawde cgroup holds the whole multiplexer, the human's session included, so a memory limit there stalls or kills
everything. Fleet pushes bypass main's required checks, so the proof before the push is the only gate, and a workflow
triggered only by `pull_request` never runs.
