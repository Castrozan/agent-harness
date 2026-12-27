# Shipping skills from a repository

Every owned repository ships its skills as an [Agent Plugins](https://agent-plugins.org/specification) package, and the
dotfiles merge those skills into their one `dotfiles` plugin for Claude Code, Codex, OpenCode, Pi and Grok Build. A
repository needs no marketplace or install code of its own to reach that plugin.

## In the repository

1. Put `plugin.json` at the root: `$schema` `https://agent-plugins.org/schemas/1.0.0/plugin.schema.json`, plus `name`,
   `version`, `description` and `repository`.
2. Put each skill at `skills/NAME/SKILL.md` with `name` and `description` frontmatter. `NAME` must be unique across the
   dotfiles and every listed repository.
3. Write each skill's Markdown in the dotfiles' instruction format or the instruction-format check fails: only `###`
   headings followed by paragraphs, inline code and inline links, no lists, tables or code blocks. Limits are 6 prose
   lines a paragraph, 20 a section, 150 a file, 300 lines in all, 120 characters a line, 40 words a sentence, and a
   `description` of at most 35 words in two sentences. Move longer detail into `skills/NAME/references/`. The rules live
   in [`ai_instruction_format.py`](../quality/evaluations/instructions/ai_instruction_format.py).

Add `.claude-plugin/` or `.codex-plugin/` manifests only when people install the repository without the dotfiles.

## In the dotfiles

1. Pin the repository as an input in `repository/flake-assembly/dependencies/flake.nix`, then run
   `nix flake update dependencies/NAME`. A repository that is not a flake sets `flake = false`. A repository of scripts
   only belongs as a submodule under `tools/` instead and runs live from there.
2. Add `inputs.NAME`, or the `tools/NAME` path, to `skillPackages` in
   [`component-skills.nix`](../agent-instructions/interactive-skill-catalog/component-skills.nix).
3. To list a skill in every session, add its name to `defaultInteractiveSkillNames` in
   [`interactive-agent-skills.nix`](../agent-instructions/interactive-skill-catalog/interactive-agent-skills.nix).
   Otherwise the `all-skills` index routes to it.
4. Rebuild. Skills appear as `dotfiles:NAME` in new sessions.

## Hooks, MCP servers, agents and commands

`skillPackages` carries skills only. Evaluation fails for a listed repository with `hooks`, `agents`, `commands`,
`mcp.json` or `.mcp.json` at its root, so nothing is dropped silently. Such a repository keeps the same layout and the
dotfiles wire each part explicitly:

| Part | Where the dotfiles wire it |
| --- | --- |
| Skills | `agent-instructions/interactive-skill-catalog/skill-set-builders.nix`, as Wellput does |
| Hooks | `hooks/flat-hook-scripts-directory.nix` and the shared dispatchers, as Wellput does |
| MCP servers | `agent-instructions/production-plugin/mcp-servers.nix` |
| Agents | `agent-instructions/rulesync/sources/subagents/` |

Claude Code interface mods are not portable plugins; they stay pinned in `harnesses/claude-code/plugins/mods/default.nix`.

## Repositories that are not loaded

Skills of a repository the dotfiles do not list stay out. That covers forks whose skills are upstream's (herdr,
nix-openclaw, rulesync), repositories whose skills serve only their own project, payload or example repositories, and old
copies of the dotfiles. The dotfiles' own `orchestrate` skill also covers a2a, Rex and herdr, so the orchestrator
repository's skill is not loaded. `agent-harness` and `dotfiles-private` are read from their source directories, and
cache-tax, cc-crayon and airquote reach Claude Code as mods. Hex's skills come from the upstream Hex release, which is
not an owned repository; `machine-configuration/voice` installs them. Marketplaces owned by others stay declared per
machine in `private-configuration/machines/HOST/claude-plugins.nix`.
