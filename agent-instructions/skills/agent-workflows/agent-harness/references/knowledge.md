### Claude paths

A transcript is `~/.claude/projects/<slug>/<session-id>.jsonl`, the slug being
`re.sub(r"[^a-zA-Z0-9]", "-", absolute_cwd)`; replacing only slashes finds nothing. `CLAUDE_CONFIG_DIR` relocates the
whole tree, settings, plugins and `.claude.json`, while the login stays in the keychain, so it isolates a test launcher.
OpenCode ignores it and uses `~/.config/opencode`.

### Working directory drift

The Bash tool's directory can drift to another repository between calls. Use `git -C /absolute/path` and an absolute `cd`
for nix and builds. When a push names a remote you did not expect, inspect that remote's refs before reverting anything.

### Claude budgets and subagents

The subscription meters Opus separately from every other model, shared with web and desktop. Built-in subagents inherit
the session model. The `subagent-budget-guard` hooks deny forks and any spawn above Haiku or Sonnet in keyboard-driven
sessions; background sessions and workflow `agent()` calls bypass them. `agent()` silently drops unknown options,
`maxTurns` included, so bound a call in its prompt and read its transcript under `subagents/workflows/wf_*`.

### Claude statusline

It renders only when conversation state changes, so an idle pane showing a wrong number is a frozen frame. GNU `stat`
flags fail on darwin.

### Claude connectors and mods

Account connectors are switched on at the server; `deniedMcpServers` in
`harnesses/claude-code/settings/global-settings.json` is the only declarative off switch.

A Team or Enterprise login, a managed settings file or a HIPAA policy seats `cc-plugin-sec-default`, which withholds
`classic.*`, `prompt.compose` and `session.compact` from user mods; a personal Max login does not.
`oauthAccount.organizationType` in `~/.claude.json` names the account and `claude --debug` logs the decision. The seat
survives a login switch until restart, and nothing in user settings disables it.

### Codex

Hooks use Claude's event names with timeouts in seconds. A denial is JSON with exit zero, or a reason on stderr with exit
two; an input rewrite needs an explicit allow, and a rewrite combined with a denial is invalid. Writes arrive as
`apply_patch`. Follow the [native protocol](https://learn.chatgpt.com/docs/hooks), not Claude's schema.

The `codex` wrapper injects sandbox and approval flags; passing them again is a duplicate-argument error. A Codex bridged
over MCP has no approval channel, so any setting below full access rejects escalations and strands it. Codex silently
skips a skill whose `SKILL.md` is itself a symlink, which a recursive home-manager entry produces; link the directory.

### Skill directories

Claude loads `--add-dir <dir>` skills only from `<dir>/.claude/skills/<name>/SKILL.md`; any other path loads nothing and
logs nothing. On a name collision the machine's copy wins.

### Probing wrappers

A packaged harness runs through a wrapper that exports its environment again, so unsetting a variable in your shell proves
nothing. Probe the unwrapped binary and check the variable in the running process.

OpenCode accepts `--prompt` with `--session` or `--continue` and drops it; type the prompt into the resumed interface.
