# Rulesync configuration generation

Rulesync compiles the public Claude Code, Codex and OpenCode agent definitions during the Nix build, and generates the
Claude Code, Codex and OpenCode V2 hooks from the shared hook source. Nix owns native deployment and activation, Python
dispatchers keep policy decisions, and Sentry still produces plugin discovery from the complete package.

Public agents come from the canonical Rulesync subagents, delivered as native Claude and OpenCode definitions with
explicit target metadata; Codex declares each role in its config. Hooks come from the shared Rulesync hook source with
target overrides, delivered through Claude settings, managed Codex requirements and the generated OpenCode V2 plugin.
Skills, MCP and workflows keep their existing owners and runtimes. The generated configuration and its inputs travel
inside the production plugin.

Generated agent metadata is checked against each canonical target section, and the body is preserved apart from boundary
newlines. Native OpenCode names come from the canonical definition. Codex spawns a role only when its managed
configuration declares it under `[agents.<name>]`.

## Build isolation

The dependency lock pins Rulesync. Generation uses project mode in fresh output directories with isolated home roots, so
the generator never operates on a live profile. Rulesync can skip malformed subagents with exit status zero, so the build
requires every expected native file and rejects unexpected outputs. Failed builds discard their partial output.

## Retained boundaries

Rulesync reconstructs skill frontmatter and does not preserve arbitrary fields; skill payloads stay with the
complete-package projection. The immutable Rulesync fork generates the OpenCode V2 command runtime when the config
selects `opencode.apiVersion: 2`. The policy transport converts native tool arguments to the dispatcher protocol and
translates replacement inputs back. Runtime generation belongs to Rulesync; policy normalization stays in the harness.

Claude settings merge generated registrations with Herdr's native session hook. Codex's generated JSON becomes
`/etc/codex/requirements.toml`, preserving managed hook trust. The former OpenCode bridge is removed during activation so
each event has one command registration. Commands keep target-specific timeout budgets and the private per-host
prohibited-word exemptions. OpenCode V2 has no native Stop veto: its adapter observes completion and requests at most one
synthetic correction, while Claude and Codex use native Stop decisions. OpenCode does not support pre-tool context
injection.

The Claude-to-OpenCode converter remains for private agent definitions. Executable workflow commands keep their workflow
engine and are not converted into prompt files or skills. Pi reply correction keeps its existing runtime. Receiving an
extension does not establish that a harness executes it, so configuration discovery, native execution and model
adherence are separate claims; check native behavior with the final emitted files and exact installed clients in isolated
profiles, since parsing or callback fixtures alone do not prove hook execution.

Upstream contracts: [Rulesync plugin packaging](https://rulesync.dyoshikawa.com/guide/plugin-packaging.html) and
[supported targets](https://rulesync.dyoshikawa.com/reference/supported-tools.html).
