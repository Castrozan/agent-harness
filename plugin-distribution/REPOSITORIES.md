# Shipping skills from a repository

Put `plugin.json` at its root (`$schema` `https://agent-plugins.org/schemas/1.0.0/plugin.schema.json`, `name`,
`version`, `description`, `repository`) and each skill in `skills/NAME/SKILL.md`. Pin it in
`repository/flake-assembly/dependencies/flake.nix`, or as a submodule under `tools/` when it is only scripts, and add it
to `skillPackages` in `agent-instructions/interactive-skill-catalog/component-skills.nix`. `skillPackages` carries only
skills, and evaluation fails when the repository has more: hooks, servers, agents and mods are wired in their own
modules. A repository whose hooks the harnesses already wire goes in `packagesWithHooksWiredByTheHarnesses` too.
