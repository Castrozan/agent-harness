---
name: agent-harness
description: Claude Code, Codex, OpenCode setup, hooks, skills, fleet.
---

### Placing a rule

A default for every session goes in `agent-instructions/core-rules/core.md`, a repository fact in its `AGENTS.md`, a
procedure in a skill, each with one owner. Make it a hook only when the predicate and every exception are exact; Lucas
enacts a law through `fleet-kernel enact --help`.

Listed skills are `defaultInteractiveSkillNames` in `interactive-agent-skills.nix`; `all-skills` indexes the rest.
Account connectors are switched off only by `deniedMcpServers` in `harnesses/claude-code/settings/global-settings.json`.
Nix owns every key of Codex's config except model, projects, marketplaces and plugins.

Before changing hooks read `hooks/README.md`; before agents, supervisor or heartbeats, `harnesses/clawde/knowledge.md`;
before shipping another repository's skill, `plugin-distribution/REPOSITORIES.md`.

### Traps

A resumed session keeps what it started with, so prove a change in a fresh one. Codex silently skips a skill whose
`SKILL.md` is a symlink; link the directory. Packaged harnesses run through a wrapper that re-exports its environment. A
Team or Enterprise login withholds some mod events.

A workflow that calls models stays at two calls unless Lucas accepted more. Its `agent()` silently drops unknown
options, so state limits in the prompt. Dotfiles workflows are YAML under `workflows/definitions/`.

### Measuring

`scripts/transcript_token_analysis/main.py` reports tokens and skill use, `session-latency` time per phase,
`latency-baseline` a fixed task. Transcripts are gigabytes: only scripts read them. Run model evaluations only when
asked.
