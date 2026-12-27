# Codex

## Distribution

Codex builds the upstream release source with a narrow footer customization and keeps the matching prebuilt code-mode
host and companion assets. The footer shortens usage labels, caps displayed task titles and reserves space for the thread
identifier, while saved session names and terminal titles keep their full text. The package runs focused renderer tests
and limits compilation concurrency to bound memory. Keep other customization in supported configuration, hooks and the
launcher.

## Interactive sessions

The launcher starts a private app-server on a Unix socket for each interactive terminal and stops it when the terminal
client exits, so package upgrades apply to new launches without closing existing terminals. Explicit remote connections
and `--no-daemon` keep their native behavior; noninteractive commands and autonomous callers use the upstream launch path.

SessionStart derives the session's Servant from the thread ID and names it through that terminal's server.
UserPromptSubmit asks the session model to pick a concise title from the conversation's goal and saves
`Servant | session name` through the native naming command, with no separate title-generation request. Custom titles stay,
unnamed and first-prompt-preview titles get a generated name, and a title changed after the hook ran is preserved. Until a
title exists the footer and terminal title show the Servant's name without brackets. Resume and compaction keep the
identity, and forks derive a new one from their new ID.

Native profiles carry interactive instructions and workspace overrides. Nix deploys their immutable sources separately and
seeds writable profile files during activation. Codex can save model and reasoning selections into those files, and
rebuilds preserve them unless the workspace explicitly declares the setting; instructions and other workspace settings stay
declarative. Profiles reuse the main configuration's merge policy for project trust, marketplaces, plugins and hook
approvals, and a malformed profile file fails activation without being overwritten.

The remote app-server accepts configuration writes only to the base user config, so the private connection adapter saves
model and reasoning selections to the selected profile after a successful native acknowledgement and leaves the base
settings alone. Other requests keep their native behavior.
