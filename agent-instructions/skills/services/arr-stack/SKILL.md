---
name: arr-stack
description: Run chise's Jellyfin, Jellyseerr requests, friend accounts, manga.
---

### Requests

`arr-status`, `arr-media` and `arr-users` exist on chise only; read each `--help`. Search, match title, year and type,
then request by TMDB ID; TV needs its seasons. Ask when a title is ambiguous. A successful request is queued, not
downloaded. `cancel` withdraws only the request, and `remove` deletes library files, for the verified Discord operator
only; neither purges torrents, so say what remains.

### Accounts

`arr-users create` makes the Jellyfin user that Jellyseerr shares, and prints the password once: relay it that turn.
Never work around its refusal to touch an administrator. Permissions come from `services.arrStack.accounts` and
dashboard edits vanish at the next rebuild. Requests from an admin login bypass each user's routing.

### Debugging

"Download chain idle" is normal; only Jellyseerr unreachable is a failure. The apps never retry an empty search, so
rerun a request stuck on pending. A finished download that never imports is usually a title mismatch, visible only when
the queue query includes unknown items.

Manga is separate, in Suwayomi, configured in its Compose service. If its WebView breaks after a Chromium bump, run
`ldd` on the downloaded `libcef.so` and add the missing libraries to the module.
