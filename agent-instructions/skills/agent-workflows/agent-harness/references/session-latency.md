### Session latency question and tool

Use this to find where Claude Code and Codex session wall time goes. Run `session-latency --days N`, which wraps
`scripts/session_latency/main.py` from this skill; it reads `~/.claude/projects` transcripts and `~/.codex/sessions`
rollouts and prints one report. Add `--trend` for one row per day, to check whether a speed change held.

The report splits active time into model, tool-blocked, harness gap and idle, then lists model request phases, tool
latency buckets and the shell commands that cost the most total time. Active time is model plus tool plus harness gap;
a gap that follows a prompt or exceeds 30 seconds counts as idle instead. On 2026-12-13, over 14 days, tools blocked 58%
of active Claude time.

### Replicable speed baselines

Run `latency-baseline <task> <harness> <label>` to time one headless agent on a fixed task and print passed checks and
wall seconds; `--help` lists the tasks. Compare a speed change only against runs of the same task and harness, and run
each side more than once, because one run varies by minutes. The tasks' compiled tools sleep on purpose: they stand in
for slow builds, so a run that waits on them in the foreground measures blocking, not a defect.
