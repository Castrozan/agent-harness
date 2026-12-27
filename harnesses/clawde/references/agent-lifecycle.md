### Resume and session identity

The pinned session id is persisted to `~/clawde/session-ids/<agent>.json` before each launch and resumed on every restart.
A session that never wrote a transcript is a phantom (`claude --resume` says "No conversation found"); the wrapper forgets
that one id, not the record. An agent that keeps coming back unresumed means the launcher crash-loops before it execs the
harness, so no id is ever persisted. The id is a launch request, not an observation: `/clear`, `/rewind` and compaction
forks mint new ids the wrapper never learns, so diagnose from the transcript directory, which is slugged from the harness
process's cwd at launch.

### A rebuilt change is not a live change

Per-agent runtime config is re-read on wrapper restart, so the rebuild's own post-switch `clawde-redeploy` nudge applies
it on every platform. Wrapper code needs a full respawn. A `SKILL.md` edit is dormant on a resumed agent until the next
session rotation. A codex resume restores the model recorded in the session and ignores `config.toml`, so delete the
session record and kill the process. Codex channel resumes keep their original `developer_instructions` (`-c` cannot
update them), so personality changes need a fresh channel session, and the channel's resumable marker is separate from
the window's session record.

### A supervisor restart spares everything sharing its cgroup

The unit sets `KillMode = process` and no `ExecStop`, so a restart kills only the supervisor pid; the journal logs
`Unit process N remains running after unit stopped` for the multiplexer server, wrappers, harnesses and the human's own
session. `X-RestartIfChanged = false` guarantees nothing (three restarts got through 105 activations in a week), so read
live store paths. A restart does not refresh surviving wrappers: rebuild, restart, then kill them for the supervisor to
recreate. Darwin's launchd agent restarts on rebuild by itself. A green rebuild and a live fleet on new paths are
separate facts, so compare wrapper store hashes. A home activation restarts the supervisor only when its running command
line differs from the deployed one; before it, chise ran a garbage-collected store path for three days.

### Supervisor reconciles by wrapper identity

Reconciliation matches live `wrapper.py --agent-name X --config-file C` processes, never window names, terminating
duplicates and orphans and creating a window only when no wrapper runs. When a window survives its dead wrapper (the
restored-from-resurrect case: a bare login shell) it relaunches with a respawn that replaces the pane, never a plain
new-window. On herdr the replacement must create the new tab before closing the stale one, because herdr refuses to close
a workspace's last tab. In the wrong order the create is never reached and the agent stays dead through every poll while
its orphaned harness idles, so the pane looks alive. The reason is recorded only in the supervisor's stderr:
`~/Library/Logs/clawde.err.log` on darwin, `journalctl --user -u clawde` on NixOS.

### A channel bridge is a headless sidecar, not a window

A harness with no in-process transport gets a bridge: a sidecar the supervisor owns, with no tab, logging to
`~/clawde/sidecar-logs/<name>.log` and found through the `pgrep` pattern its adapter declares. That pattern must not carry
the script's store path, or an edit orphans the old bridge and two clients answer on one bot token (an eval check fails
the build on a store path). A shell command containing a reconcile pattern is itself terminated as a duplicate, so build
the pattern at runtime or inspect from a script file. The supervisor records the launched command in
`<name>.log.spawned-command` and replaces any live process whose record differs, so new bridge code goes live within one
poll; a bridge with no record is replaced once. The bridge reads the agent's launch config and resolves the active harness
per message, so `clawde harness <agent> <harness>` or a failover rewires Discord without a restart. Each turn is recorded
against that harness, which is what lets a heartbeat-less channel agent accrue refusals and fail over.

### Taking an agent offline

`agent-enable.nix` filters `enable = false` agents out of `config.clawde.agents`: no window, sidecar or heartbeat, and any
module looking the agent up by name fails evaluation. `onDemand = true` only stops the supervisor starting it until
`clawde start <agent>` writes a lease file; a `sidecarLifetime = "service"` bridge keeps answering Discord, and nothing
rejects `onDemand` with a heartbeat interval, though only having no window stops the schedule. Deleting an agent with its
own multiplexer session leaves that session and wrapper running forever, because the supervisor never kills sessions
absent from the spec; kill them by hand. Gateway-scheduled agents keep their crons after being disabled. An on-demand
agent vanishing one idle timeout after `clawde start` did not crash: the lease expired (the file disappears at
`started_at` plus the timeout). The idle clock reads transcript mtimes under the workspace, so an unseen conversation
reads as none.

### Launch on trigger, heartbeat gates and active hours

A `launchOnTrigger` agent runs one non-interactive turn per gate edge and holds no process or tab otherwise. Exactly one
component may consume the edge fingerprint, since the gate fires only on change. The supervisor spends the pending launch
when it starts the wrapper, so a turn dying inside one poll is not relaunched. A cheap heartbeat points
`heartbeatGateCommand` at the change gate with its own probe, and the probe must print the decision, not the state: fold
in a field the agent ignores or peers move and traffic manufactures an edge every tick, degrading it to level-triggered
(the steward woke 73 times in a day on dirty flags, shas and raw CI state). Print commits behind, not shas; a failing
boolean, not the run phase. The active-hours gate lives in the supervisor and fails open. A one-shot turn cannot block on
a long detached validation, so such work needs a warm headed session.

### Multiplexer backend

An agent's session field is the workspace label. The backend is chosen by an environment variable the pane-run command
does not propagate, so the supervisor must inject it into the wrapper command, or the heartbeat driver falls back to the
retired backend and crash-loops. Pane-state detection must read the pane `tail`: the harness renders inline, so a wide
capture false-reads an idle prompt on a pane wedged at a pre-prompt modal. Herdr and Rex hold a workspace only while an
agent runs in it. Rex keeps a session whose last block exited and `rex session inspect` then omits `windows`: read that as
empty, never a failed read, or every launch is refused.

### Channel gating

A Discord agent that sends but receives nothing is almost always the plugin's access gate, an empty per-agent
`access.json`, not intents, gateway, version or network: outbound is REST, inbound is gated. Each host needs its own bot
token, since the secrets decrypt everywhere and two hosts on one token collide. An explicit MCP config file excludes a
plugin-provided channel, because the strict flag loads only the named servers and silently takes the bot offline.

### A parked agent passes every liveness probe

A provider refusing work looks like a quiet healthy agent: the wrapper runs, the heartbeat is accepted, and the pane idles
because a refusal returns in about two seconds. The pane check short-circuits on the idle prompt before any quota banner,
and opencode's banner scrolls away. `pane_is_at_idle_prompt` means "accepts input", not "working", and claude draws its
input box permanently. The honest signal is what the harness wrote. Opencode and codex report working state to herdr,
which the driver samples after each send; that channel only votes productive. Claude keeps a transcript, so the driver
counts entries just before sending and compares at the next send: a refusal adds only the prompt, a real turn adds at
least one answer, and measuring after the send would miss turns finishing inside the window. Three empty ticks in
`~/clawde/harness-productivity/<agent>.json` is the signature, read by the supervisor and health probe. Failover covers
heartbeat agents and bridged channel agents, not `launchOnTrigger`, which has no driver.

### A failover is a loan, not a move

Failover through `harnessFallbackChain` writes the same override as `clawde harness`, so the automatic one wins over a
manual pin. It carries an expiry and `superseded_harness`, sending the agent home a day later and making
`clawde harness <agent>` say moved, not pinned. Rotation starts at the declared harness and wraps, so a chain that all
refuses keeps cycling. An empty chain stays parked deliberately and the health probe turns red.
