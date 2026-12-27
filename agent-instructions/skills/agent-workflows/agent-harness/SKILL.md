---
name: agent-harness
description: Debug or configure Claude Code, Codex or OpenCode itself, including settings, skills, hooks, models, tokens, transcripts and MCPs.
---

### Trust live state

A deployed file does not prove a harness loaded it, and a resumed session keeps state from before a rebuild. Compare the
declared source, the running process and the session before calling a documented behavior a defect. Restart a session
with `agent-session`, after its replacement is ready.

### Where configuration lives

Shared MCP servers live in `agent-instructions/production-plugin/mcp-servers.nix`, agent-only Claude servers in
`harnesses/claude-code/mcps/default.nix`, private Codex servers in `harnesses/codex/config.nix`. Codex's live config is
seeded from Nix, which wins every key except model, projects, marketplaces and plugins.

Kira's private marketplaces and their Git credential rule live in its `private-configuration` machine modules. Never use
`/plugin marketplace add` or `remove`, hand-edit managed records under `~/.claude`, or put keys in URLs, settings,
repositories or the keychain.

### Placing a rule

Universal session-long defaults go in core, repository facts in its `AGENTS.md`, harness mechanics in that harness's
surface, bounded procedures in a skill. A rule needed across turns or compaction never lives only in a skill. Each rule
has one owner; others link to it. Turn it into a hook only when its predicate and every exception are exact, or the hook
becomes a rival policy engine.

Before moving a duplicated, missing or stale rule, trace it live: source, generated copy, injection, session cache,
resume and compaction. Install the new owner before deleting the old, then test a fresh and a resumed session with an
ordinary request that does not name the rule.

### Chapters

Read [knowledge](references/knowledge.md) for harness traps, [workflows](references/workflows.md) before writing a
workflow that calls models, and [measuring](references/measuring.md) before judging tokens, compaction or speed.
