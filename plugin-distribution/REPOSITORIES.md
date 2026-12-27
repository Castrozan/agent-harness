# Shipping skills from a repository

Every owned repository ships its skills as an [Agent Plugins](https://agent-plugins.org/specification) package, and the
dotfiles merge those skills into their one `dotfiles` plugin. Claude Code, Codex, OpenCode, Pi and Grok load that plugin,
so a repository needs no marketplace or install code of its own to reach them.

## In the repository

1. Put `plugin.json` at the root:

   ```json
   {
     "$schema": "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json",
     "name": "example",
     "version": "0.1.0",
     "description": "What the plugin lets an agent do.",
     "repository": "https://github.com/Castrozan/example"
   }
   ```

2. Put each skill at `skills/NAME/SKILL.md`, with `name` and `description` frontmatter. `NAME` must be unique across the
   dotfiles and every listed repository.
3. Write each skill's Markdown in the dotfiles' instruction format, or the rebuild or the dotfiles CI fails. The body
   holds only `###` headings followed by paragraphs, with inline code and inline links: no lists, tables or code blocks.
   Limits are 6 prose lines a paragraph, 20 a section and 150 a file, 300 lines a file in all, 120 characters a line, 40
   words a sentence, and a `description` of at most 35 words in two sentences. Move longer detail into
   `skills/NAME/references/`. The rules live in
   [`ai_instruction_format.py`](../quality/evaluations/instructions/ai_instruction_format.py).

Add `.claude-plugin/` or `.codex-plugin/` manifests only when people install the repository without the dotfiles.

## In the dotfiles

1. Pin the repository as an input in `repository/flake-assembly/dependencies/flake.nix`, then run
   `nix flake update dependencies/NAME`. A repository that is not a flake sets `flake = false`.
   A repository of scripts only becomes a submodule under `tools/` instead, and runs live from there.
2. Add `inputs.NAME`, or the `tools/NAME` path, to `skillPackages` in
   [`component-skills.nix`](../agent-instructions/interactive-skill-catalog/component-skills.nix).
3. To list a skill in every session, add its name to `defaultInteractiveSkillNames` in
   [`interactive-agent-skills.nix`](../agent-instructions/interactive-skill-catalog/interactive-agent-skills.nix).
   Otherwise the `all-skills` index routes to it.
4. For a private repository, add a stub under `repository/verification/nix-checks/` with the same layout, and its
   override in `.github/actions/nix-setup/action.yml`, because public CI cannot fetch the input.
5. Rebuild. Skills appear as `dotfiles:NAME` in new sessions.

## Hooks, MCP servers, agents and commands

`skillPackages` carries skills only. Evaluation fails for a listed repository with `hooks`, `agents`, `commands`,
`mcp.json` or `.mcp.json` at its root, so nothing is dropped silently. Such a repository keeps the same layout, and the
dotfiles wire each part explicitly:

| # | Part | Where the dotfiles wire it |
| --- | --- | --- |
| 1 | Skills | `agent-instructions/interactive-skill-catalog/skill-set-builders.nix`, as Wellput does |
| 2 | Hooks | `hooks/flat-hook-scripts-directory.nix` and the shared dispatchers, as Wellput does |
| 3 | MCP servers | `agent-instructions/production-plugin/mcp-servers.nix` |
| 4 | Agents | `agent-instructions/rulesync/sources/subagents/` |

Claude Code interface mods are not portable plugins. They stay pinned in `harnesses/claude-code/plugins/mods/default.nix`.

## Inventory

Scanned on 2026-12-26 across the 146 repositories on the Castrozan GitHub account.

| # | Repository | Ships | How the dotfiles load it |
| --- | --- | --- | --- |
| 1 | avatar | `skills/avatar` | `skillPackages` |
| 2 | home-assistant | `skills/home-assistant` | `skillPackages` |
| 3 | memory-system | `skills/memory-system` | `skillPackages` |
| 4 | read-it-later | `skills/ril` | `skillPackages` |
| 5 | wellput | `skills/wellput` and hooks | Explicit wiring, because it ships hooks |
| 6 | orchestrator | `skills/orchestrate` | Not loaded: the dotfiles' own `orchestrate` skill also covers a2a, Rex and herdr |
| 7 | agent-harness, dotfiles-private | The dotfiles' own skills | Read from their source directories |
| 8 | cache-tax, cc-crayon, airquote | Claude Code mods | `mods/default.nix` |
| 9 | CrimsonDesertAgent | Its own Claude plugin | Not loaded: used only beside the game |
| 10 | clawde, verdr | Payload or example files | Not skills for these sessions |
| 11 | claude-code-flake, tackroom, two private repositories | Skills for their own projects | Not loaded |
| 12 | herdr, nix-openclaw, rulesync | Forks | Not loaded: the skills are upstream's |
| 13 | dotfiles-nixci-probe | An old copy of the dotfiles | Not loaded |

Hex's skills come from the upstream Hex release, which is not an owned repository; `machine-configuration/voice` installs
them. Marketplaces owned by others stay declared per machine in `private-configuration/machines/HOST/claude-plugins.nix`.
