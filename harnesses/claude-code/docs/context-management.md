# Claude Code context management

Fable models, Sonnet 5 and later, Haiku 5.5 and Opus 4.7 and later run the 1M window by default, with no `[1m]` suffix;
older 1M-capable models take the suffix (`/model claude-opus-4-6[1m]`). See
[model configuration](https://code.claude.com/docs/en/model-config). `CLAUDE_CODE_DISABLE_1M_CONTEXT=1` pins sessions to
200K and is unset here. It lowers the hard wall and buys no quality at equal fill.

## Resume 500

`claude --resume <id>` rebuilds the full raw history from the session `.jsonl`. When tool results were huge (parallel
subagent outputs of 300 to 400 KB each, big file reads), the payload exceeds what the API accepts and it answers
`API Error: 500 ... Internal server error` instead of a 413. The file is intact and the session is not recoverable by
resume. Autocompact shows small token counts because it tracks the live compacted state, not the raw history. Prevent it
with smaller sessions, earlier compaction, and heavy work in subagents.

## Compaction settings

`CLAUDE_CODE_AUTO_COMPACT_WINDOW` and `CLAUDE_AUTOCOMPACT_PCT_OVERRIDE` live in `settings/environment-variables.nix`; read
that file for the values. The trigger is `min(window x pct/100, window - 13000)`, so the base window and the percentage
must describe the same window: a 200K base on a 1M model compacts at about 180K and wastes the rest. Keep the base equal
to the real window of the models sessions run, which keeps the blocking level (`window - 3000`) at the true API wall.
Quality tracks context fill, not window size, so the design is a low percentage as the trigger with the large window
held as headroom, at the cost of more frequent compaction.

Setting the base also fixes the status line: with nothing set it reads `N% context used` against the hard wall, and with
it set it reads `N% until auto-compact`, counting down to the real trigger.

To disable auto-compaction use `claude config set -g autoCompactEnabled false`, which writes `~/.claude.json`. The same
key in `~/.claude/settings.json` is silently ignored, and the `/config` toggle lasts one session.

Every compaction, automatic or manual, carries a standing brief from the `compaction-brief` plugin under
`plugins/mods/`: its `session.compact` hook appends the brief after any text typed after `/compact`. A settings-file
`PreCompact` hook cannot do this, because it can only block a compaction. Idle compaction is native
([`idleCompaction`](https://code.claude.com/docs/en/settings-reference#idlecompaction), on by default); read upstream for
its thresholds.

## Model and effort

The model is runtime-owned: `model` stays in the mutable `settings.json` across rebuilds, the `claude` wrapper passes no
`--model`, and an agent needing another model passes `--model` at launch. `/model <alias>` switches mid-session with the
history intact. Claude Code has no autonomous model switching beyond `opusplan`.

## Cost and cache

Re-reading history (`cache_read`) dominates cost: every tool result is re-sent on each later turn until compaction or
`/clear`. Keep the working set small, delegate heavy reads to subagents, and `/clear` at task boundaries. Output caps
(`MAX_MCP_OUTPUT_TOKENS`, `BASH_MAX_OUTPUT_LENGTH`) are in `environment-variables.nix`.

Never set `FORCE_PROMPT_CACHING_5M`: a subscription gets the 1-hour TTL for free and this shortens it. The cache key
includes model and effort, so switching either mid-session, or using `opusplan`, reprocesses the whole history uncached.
Keep MCP tools deferred through Tool Search so a server connecting or disconnecting only appends; never force tools
upfront or add an `alwaysLoad` exemption.

Measure token use and replay a compaction threshold against real sessions with the
[token analysis](../../../agent-instructions/skills/agent-workflows/agent-harness/references/token-analysis.md) chapter.

## Scrollback

The fullscreen TUI renders on the alternate screen with DECSTBM scroll regions, so streamed output never reaches
multiplexer scrollback, and stripping alt-screen does not stop the escapes. The durable record is the session jsonl under
`~/.claude/projects/<encoded-cwd>/`, reachable with `claude --resume <uuid>` or a direct read, including sessions from
other windows and background agents.
