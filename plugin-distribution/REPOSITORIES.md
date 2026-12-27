# Shipping skills from a repository

1. In the repository, put `plugin.json` at the root (`$schema` `https://agent-plugins.org/schemas/1.0.0/plugin.schema.json`,
   `name`, `version`, `description`, `repository`) and each skill in `skills/NAME/SKILL.md`, in the format of the
   `instructions` skill. `NAME` is unique across all of them.
2. Pin it in `repository/flake-assembly/dependencies/flake.nix`, with `flake = false` when it is not a flake, and run
   `nix flake update dependencies/NAME`. A repository of scripts is a submodule under `tools/` instead.
3. Add `inputs.NAME` or the `tools/NAME` path to `skillPackages` in
   `agent-instructions/interactive-skill-catalog/component-skills.nix`. List it in every session through
   `defaultInteractiveSkillNames`; otherwise `all-skills` routes to it.
4. Rebuild and open a new session.

`skillPackages` carries only skills, and evaluation fails when the repository also has hooks, agents, commands or MCP
servers. Wire those explicitly, as Wellput does: hooks in `hooks/flat-hook-scripts-directory.nix`, servers in
`agent-instructions/production-plugin/mcp-servers.nix`, agents in `agent-instructions/rulesync/sources/subagents/`, Claude
Code mods in `harnesses/claude-code/plugins/mods/default.nix`.
