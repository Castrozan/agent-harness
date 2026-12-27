### Sessions and supervisor

A rebuild is not a live change: the supervisor's restart spares the multiplexer, wrappers and harnesses, so compare
wrapper store paths and kill the stale ones. A Codex resume keeps its old instructions and model. The supervisor matches
running `wrapper.py --agent-name X --config-file C` processes and kills duplicates, so a shell command containing that
text is killed too: inspect from a script file. Its reasons appear only in `~/Library/Logs/clawde.err.log` or
`journalctl --user -u clawde`.

`enable = false` removes an agent. `onDemand = true` only waits for `clawde start <agent>`, and vanishing after the idle
timeout is its lease ending. A harness without its own transport gets a bridge, a sidecar without a tab logging to
`~/clawde/sidecar-logs/<name>.log`; it reads the active harness per message, so `clawde harness <agent> <harness>` needs
no restart. A Discord agent that sends but never answers nearly always has an empty `access.json`.

### Triggers and health

A `launchOnTrigger` agent runs one turn per gate edge, and one component consumes that edge. The probe prints the
decision, not the state, or it fires every tick. Work that waits for a long validation needs a warm session.

An agent out of quota looks healthy. Trust what the harness wrote: three empty ticks in
`~/clawde/harness-productivity/<agent>.json`, or a quota banner in the pane's tail. `harnessFallbackChain` overrides a
manual pin and hands the agent back a day later.

### Proving a deploy

Compare `/run/current-system` with the closure validation built. Fleet pushes bypass main's required checks, so the
proof before the push is the only gate. The clawde cgroup holds the whole multiplexer, the human's session included, so
a memory limit there stalls or kills everything.
