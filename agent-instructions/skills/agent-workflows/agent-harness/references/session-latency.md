### Session latency question and tool

Use this to find where Claude Code and Codex session wall time goes. Run `session-latency --days N`, which wraps
`scripts/session_latency/main.py` from this skill; it reads `~/.claude/projects` transcripts and `~/.codex/sessions`
rollouts and prints one report. Add `--trend` for one row per day, to check whether a speed change held.

The report splits active time into model, tool-blocked, harness gap and idle, then lists model request phases, tool
latency buckets and the shell commands that cost the most total time. Active time is model plus tool plus harness gap;
a gap that follows a prompt or exceeds 30 seconds counts as idle instead. On 2026-12-13, over 14 days, tools blocked 58%
of active Claude time.
