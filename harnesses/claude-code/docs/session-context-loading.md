# Session context loading

What reaches a session, from which file, through which mechanism. Verified against the Nix modules under `harnesses/*/`
and `agent-instructions/interactive-session`.

## Always-on rules

Every harness reads `agent-instructions/core-rules/core.md` through a live symlink: `~/.claude/CLAUDE.md`,
`~/.codex/AGENTS.md`, `~/.config/opencode/AGENTS.md`, `~/.pi/agent/AGENTS.md` and `~/.grok/AGENTS.md`. Editing
`core.md` is live without a rebuild. Claude's auto memory is off (`CLAUDE_CODE_DISABLE_AUTO_MEMORY=1` in
`settings/environment-variables.nix`), so no per-directory memory index loads. The checkout's `AGENTS.md` links to
`agent-instructions/project-context/dotfiles-agent-instructions.md`.

## Interactive-only rules

Only a human-driven session gets the reply rules. `agent-instructions/interactive-session` joins the sources into one
file, refreshed by the launcher at each start, and the launcher exports `AGENT_INTERACTIVE_PREFERENCES_PATH` pointing at
it. That variable is the marker the hooks read (`hooks/runtime/common/interactive_session_detection.py`); a session
without it is not format-guarded. Never infer interactivity from the absence of `CLAWDE_AGENT_NAME`.

Claude: the `claude` wrapper (`launch/interactive-claude-command.nix`, `scripts/launch-interactive-claude.sh`) appends
`~/.claude/interactive-session-system-prompt.md` with `--append-system-prompt-file`. That file joins
`interactive-communication.md`, `core-rules/servant-identity.md` and `launch/reply-styling.md`. The wrapper also passes
`--plugin-dir` and `--settings` for the interactive mods and settings, and no `--model` or effort flag.

Codex: `~/.codex/interactive-session-instructions.md` is passed as developer instructions by `codex/package/wrapper.nix`.
OpenCode: `~/.config/opencode/interactive-session-instructions.md` joins the config `instructions` list in `opencode.nix`,
and `scripts/launch_opencode.sh` exports the marker. Pi: `~/.pi/dotfiles/interactive-reply-rules.md` is appended with
`--append-system-prompt` by `pi/scripts/launch-pi-with-the-interactive-reply-rules.sh`, skipping non-interactive
invocations such as `--print`.

Clawde: an agent opts in with `claudeInteractiveSessionSettings`, and `clawde/harnesses/default.nix` then appends the same
prompt and exports the marker for that agent's Claude window. Every other clawde command exports an empty marker so an
inherited one cannot leak in.

## Skills

The `dotfiles` plugin bundle at `~/.local/share/agent-plugins/dotfiles` carries every catalogued skill, and
`interactive-skill-catalog/interactive-agent-skills.nix` decides what a session sees. `defaultInteractiveSkillNames` is
the curated machine tier of eager descriptions. Other skills are listed in the generated `all-skills` index, so their
`knowledge.md` stays reachable. Private per-machine skills (`private-configuration/machines/<hostname>/skills`) stay out of
the index unless the machine lists them in `indexed-skill-names.nix`. `global-settings.json` hides unused built-in skills
and agents from the start-up listing.

`dotfilesRepoSkillNames` (`agent-harness`, `nix`) skip the machine tier and the index. `dotfiles-repo-skills-home-manager.nix`
links them into the checkout's `.claude/skills`, `.grok/skills` and `.opencode/skills`, so they load only inside
`~/.dotfiles`. Codex discovers skills only under `$CODEX_HOME`, so it reads those two by the paths the dotfiles `AGENTS.md`
names. Claude also discovers `<repo>/.claude/skills` by walking up from the working directory. Clawde agents get curated
sets from `~/.local/share/claude-skill-sets/<set>/.claude/skills` (`clawde/agent-skill-sets.nix`) through
`skillDirectories`, whichever harness they run.
