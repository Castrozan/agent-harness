---
name: agent-harness
description: Configure or debug Claude Code, Codex, OpenCode, hooks, skills, fleet.
---

### Trust live state

A deployed file does not prove a harness loaded it, and a resumed session keeps what it started with. Compare source,
running process and a fresh session before calling something a defect.

### Placing a rule

A default for every session goes in `agent-instructions/core-rules/core.md`, a repository fact in its `AGENTS.md`, a
procedure in a skill. Give each rule one owner. Make it a hook only when the predicate and every exception are exact; the
user enacts a law through `fleet-kernel enact --help`. Install a rule's new home before deleting the old one.

### Where things live

Shared MCP servers are in `agent-instructions/production-plugin/mcp-servers.nix`; account connectors are switched off only
by `deniedMcpServers` in `harnesses/claude-code/settings/global-settings.json`. Listed skills are
`defaultInteractiveSkillNames` in `interactive-agent-skills.nix`; the rest are indexed by `all-skills`. Nix wins every key
of Codex's config except model, projects, marketplaces and plugins. Never hand-edit managed files under `~/.claude` or run
`/plugin marketplace add`.

Before changing hooks read `hooks/README.md`; before agents, supervisor or heartbeats, `harnesses/clawde/knowledge.md`;
before shipping a plugin or another repository's skill, `plugin-distribution/REPOSITORIES.md`.

### Traps

The Bash directory drifts between calls: use `git -C` and absolute paths. Codex silently skips a skill whose `SKILL.md` is
itself a symlink; link the directory. A packaged harness runs through a wrapper that re-exports its environment, so probe
the unwrapped binary. A Team or Enterprise login withholds some mod events. A workflow's `agent()` silently drops unknown
options, so state its limits in the prompt.

A workflow that calls models stays at two calls unless Lucas accepted more: pin model and effort, never loop over findings
or files, and use code to collect and filter. Dotfiles workflows are YAML under `workflows/definitions/`.

### Measuring

`scripts/transcript_token_analysis/main.py` reports tokens and skill use, `session-latency` time per phase and
`latency-baseline` a fixed task. Never read transcripts yourself: they are gigabytes. Run model evaluations only when
asked.
