# Shipping skills from a repository

1. Put `plugin.json` at its root (`$schema` `https://agent-plugins.org/schemas/1.0.0/plugin.schema.json`, `name`,
   `version`, `description`, `repository`) and each skill in `skills/NAME/SKILL.md`.
2. Pin it in `repository/flake-assembly/dependencies/flake.nix`. A repository of scripts is a submodule under `tools/`
   instead.
3. Add `inputs.NAME` or the `tools/NAME` path to `skillPackages` in
   `agent-instructions/interactive-skill-catalog/component-skills.nix`, then rebuild.

`skillPackages` carries only skills, and evaluation fails when the repository has more. Wire hooks in
`hooks/flat-hook-scripts-directory.nix`, servers in `agent-instructions/production-plugin/mcp-servers.nix`, agents in
`agent-instructions/rulesync/sources/subagents/` and mods in `harnesses/claude-code/plugins/mods/default.nix`.
