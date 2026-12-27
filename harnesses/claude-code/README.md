# Claude Code

`claude-update-version` moves the pinned binary. Reply rules reach only human-driven sessions, which the launcher marks
with `AGENT_INTERACTIVE_PREFERENCES_PATH`: never infer that from a missing `CLAWDE_AGENT_NAME`. Clawde agents take
curated skill sets from `clawde/agent-skill-sets.nix`.

Turn automatic compaction off with `claude config set -g autoCompactEnabled false`; the same key in
`~/.claude/settings.json` is ignored. `model` belongs to the running session, so nothing here passes `--model`.
Switching model or effort sends the whole history uncached. `--resume` answering "500 Internal server error" means the
raw history outgrew the API.
