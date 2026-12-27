# Codex

Codex builds from the upstream release with a small footer patch: keep other changes in configuration, hooks and the
launcher. Each terminal gets its own app-server, so an upgrade reaches only new launches.

SessionStart names the Servant and the first prompt asks the model for a title. A title the user set always stays.

Nix seeds writable profile files. Rebuilds keep the model and reasoning Codex saved there unless the workspace declares
them; instructions and other settings are overwritten. A malformed profile fails activation and is left as it was.
