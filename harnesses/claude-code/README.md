# Claude Code

`claude-update-version` moves the pinned binary to npm's latest, or to the version given.

## What reaches a session

- Every harness reads `agent-instructions/core-rules/core.md` through a live link. `~/.dotfiles/AGENTS.md` is
  `agent-instructions/project-context/dotfiles-agent-instructions.md`.
- Reply rules reach only human-driven sessions, which the launcher marks with `AGENT_INTERACTIVE_PREFERENCES_PATH`. Never
  infer that from a missing `CLAWDE_AGENT_NAME`.
- `defaultInteractiveSkillNames` in `interactive-agent-skills.nix` decides what is listed, and `dotfilesRepoSkillNames`
  loads only in the dotfiles. Clawde agents take curated sets from `clawde/agent-skill-sets.nix`.

## Compaction and cost

The window and percentage in `settings/environment-variables.nix` must describe the same real window. Turn automatic
compaction off with `claude config set -g autoCompactEnabled false`; the same key in `~/.claude/settings.json` is ignored.
`model` belongs to the running session, so nothing here passes `--model`.

Switching model or effort, or an `alwaysLoad` server, sends the whole history uncached. Never set
`FORCE_PROMPT_CACHING_5M`, which shortens the free one-hour cache. `--resume` answering "500 Internal server error" means
the raw history outgrew the API: that session cannot be resumed.
