# Complete plugin distribution

To ship skills from another repository, follow [REPOSITORIES.md](REPOSITORIES.md).

The unit of distribution is the complete [Agent Plugins package](https://agent-plugins.org/specification). Every source
file reaches the output, including hooks, agents, commands, workflows, binaries, native manifests and client extensions;
only git metadata is excluded. Distribution keeps no artifact allowlist and does not reinterpret unfamiliar extensions.
The receiving loader owns component discovery, execution and extension semantics.

Production composition lives in `../agent-instructions/production-plugin`. Its inventory maps every selected source
artifact into the package, including indexed and repository skills outside global discovery. Harness modules register
that package and keep native bridges for capabilities their portable loaders do not execute. Native marketplace
selections and workspace enablement stay with their existing owners, and cached plugins are never promoted into global
scope. Deployment archives retired mutable projections under `~/.local/state/agent-plugins/retired-projections` once per
target, and Home Manager removes its superseded immutable links.

## Building

`agent-plugin-build SOURCE --output DESTINATION` copies a resolved package into a new bundle whose `DESTINATION/plugin`
is the complete root, which a spec-capable loader can consume directly. The source can be a marketplace checkout, a
pinned repository or a local directory. The builder checks package identity and filesystem containment, and the
receiving loader validates component definitions.

Repeated `--target` arguments add harness discovery artifacts. Claude and Codex get native marketplace catalogs. OpenCode
gets native configuration through the pinned public [dotagents CLI](https://github.com/getsentry/dotagents) and needs
`--opencode-data-root ABSOLUTE_DIRECTORY` outside the bundle; deployment must create `ABSOLUTE_DIRECTORY/NAME` before a
plugin process uses it. Pi gets `.pi/plugins/NAME`, which needs
[Pi's Agent Plugins loader](https://github.com/BlockedPath/pi-agent-plugins) and its `pi-mcp-adapter` dependency
installed. There is no skills-only Pi projection. Distribution does not install loaders or change trust decisions, and
the native discovery catalogs are local installation artifacts, not a private marketplace.

Agent Plugins v1 standardizes skills and MCP only. Other artifacts are client extensions whose semantics belong to their
loaders: delivering one preserves it for its intended client and does not translate hooks or workflows into another
client's runtime.

From Nix, `import ./default.nix { inherit pkgs; }` exposes `package` (the CLI) and
`buildPlugin { source = ...; opencodeDataRoot = ...; }`, which produces an immutable bundle with all five discovery
targets; set `targets = [];` for the complete package only. Home Manager installs the builder on Darwin and Linux. Nix
owns fetching and pinning, and builds use local inputs; the upstream renderer's optional update check has a bounded
timeout and cannot change the pinned renderer.

## Runtime notes

The Claude MCP bridge supplies native plugin variables and the portable working directory, so relative executables resolve
from the package root. OpenCode launches native command arrays with explicit working directories and environment
variables, and its projection keeps `{env:...}` and `{file:...}` values opaque instead of interpreting them. Home Manager
selects `${config.xdg.stateHome}/agent-plugins/opencode` and creates each plugin's data directory before installing the
configuration. Data survives bundle revisions, and runtime HOME or XDG overrides do not relocate it. Rebuild the
projection when either location changes. Native OpenCode neither supplies a fallback for missing configuration
substitutions nor creates MCP data directories.

Existing destinations are refused, and a failed build removes only its own new output. Directory symlinks and links
outside the package must be materialized before building; contained file links are materialized. Upstream warnings are
kept in `dotagents-install.log` or `dotagents-doctor.log`; they do not reject a complete package, and the doctor result is
advisory, but installation process failures still fail the build. Live registration, configuration merging, enablement,
removal and rollback stay with harness deployment. Keep credentials out of Nix inputs.
