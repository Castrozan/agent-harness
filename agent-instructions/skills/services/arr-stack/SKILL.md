---
name: arr-stack
description: Manage the chise media stack: Jellyfin friend accounts, Jellyseerr requests and downloads, Suwayomi manga. Use for media requests, Jellyfin users, manga.
---

### Commands

`arr-users` (friend accounts), `arr-status [title]` (one line per request with stage and download progress) and
`arr-media` (public movie and TV requests) exist on chise only. Read each `--help`; do not reconstruct flags.

`arr-media`: search the title, match year and media type, then request with the returned TMDB ID. TV needs explicit
seasons or all seasons (`status` lists valid ones). Ask when a title is ambiguous. A successful request means queued or
approved, not downloading or finished; check `status` before claiming availability. `cancel` only withdraws the request
record, so say downloads and library files are unchanged. Guests may search, request, check and withdraw through
Monster; everything else stays outside guest capability. Never substitute another command when it fails.

`arr-media remove` deletes a public movie or whole TV series from the library via Radarr or Sonarr, and is for the
verified Discord operator only. Match title, year and media type first, clarify ambiguous or unclear deletion intent,
and report removal accurately: neither request nor removal means torrent data was purged.

### Accounts

A friend is one Jellyfin account. Jellyseerr authenticates against Jellyfin with local signup off, so one login serves
both. `arr-users create` makes the Jellyfin user and imports it into Jellyseerr; never create a separate Jellyseerr
login. The generated password prints once and cannot be read back, only reset: relay it that turn and never claim to
recall it later. `arr-users` refuses to delete, disable or reset any administrator account or the Jellyfin service user;
never work around that. `create` fails rather than overwrite an existing name.

Library visibility and friend permissions are declared in the host's `services.arrStack.accounts` (implementation in
the external arr-stack flake) and re-applied on every rebuild, administrators included, by pinning
`EnableAllFolders: false` and an explicit `EnabledFolders` list. Edit those Nix options, never a Jellyfin or Jellyseerr
dashboard: dashboard edits are erased on the next rebuild. The reconcile refuses to write when a declared library is
missing from Jellyfin. Jellyseerr accounts are pinned to request and auto-approve, with one declared administrator;
requesting from an admin session bypasses per-account request routing, so log in as the intended account. Jellyfin
admin access is an agenix secret, so the tools survive a wipe-and-rebuild.

### Status and reporting

`arr-status` shows `processing (download chain idle)` when the on-demand supervisor has stopped the download chain; a
title that fails to resolve shows as `tmdb:<id>`; only Jellyseerr being unreachable is a hard failure. An arr app holds
a title under exactly one root folder, so a title the stack already holds makes a new request fail rather than move.
`arr-status` and `arr-users list` return everything: report only what the user asked about.

### Manga

Manga is a separate pipeline (Suwayomi) that never touches Jellyseerr, Prowlarr, the arr apps or the torrent client.
Jellyseerr has no manga media type; never search for a way to request manga there. Suwayomi gets manga from its own
extension sources and serves a browser reader; `arr-status` and `arr-users` do not manage it. Its download format, path,
bind address and web UI source are declared in the Compose service, so UI changes may revert on restart: edit the stack
module in the repo. Its plain HTTP port is tailnet bound and the public hostname needs owner authentication at
Cloudflare Access; it has no application login. A source login goes through the browser inside the server (globe icon
on a source or manga page); many sources carry their login in their own settings.

When the WebView dies after an upstream Chromium bump, the downloaded Chromium needs a library search path declared by
the manga module: `ldd` the downloaded `libcef.so` for newly missing sonames.

### Debugging

A request pending forever is usually a search that ran while zero indexers were active; the arr apps never retry a
search that returned nothing, so re-run it by hand once indexers are back. A finished download that never imports is
usually a title mismatch; the blocking queue item appears only when unknown items are explicitly included in the queue
query. A Jellyfin spinner on a title opened first is ffmpeg extracting subtitles from the whole file, cached afterwards;
read the unit log before suspecting the player. If a password manager shows no credential for these apps, check its
match mode: a global exact URI match silently kills autofill for every URL with a path.
