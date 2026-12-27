### Tokens

`scripts/transcript_token_analysis/main.py summary`, `tools` or `replay`, with `--days N`, reports Claude Code cost mix,
tool result weight and simulated compaction thresholds. Run it, never read transcripts yourself: they are gigabytes. Usage
repeats on every content block of a message, so raw line sums overcount. Compaction triggers at 300k tokens; replayed
cost fell until about 100k, below which compaction churn dominates. The largest levers are session length and cheaper
models for mechanical work, then start-up text. `skill-usage` ranks skills by the sessions that loaded them.

### Latency

`session-latency --days N` splits Claude and Codex session time into model, blocked tools and idle; `--trend` adds a row
per day. `latency-baseline <task> <harness> <label>` times one headless agent on a fixed task: compare only the same task
and harness, several runs per side. Its tasks use slow fake tools on purpose.
