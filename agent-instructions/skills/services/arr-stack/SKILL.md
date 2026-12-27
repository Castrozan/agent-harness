---
name: arr-stack
description: Run chise's Jellyfin, Jellyseerr requests, friend accounts, manga.
---

### Requests and accounts

`arr-status`, `arr-media` and `arr-users` exist on chise only; read each `--help`. Request by TMDB ID, with the seasons
for TV, and ask when a title is ambiguous. `cancel` withdraws only the request, and `remove` deletes library files, for
the verified Discord operator only; neither purges torrents.

`arr-users create` prints the password once: relay it that turn. Never work around its refusal to touch an
administrator. Permissions come from `services.arrStack.accounts`, and dashboard edits vanish at the next rebuild.
Requests from an admin login bypass each user's routing.

### Debugging

The apps never retry an empty search, so rerun a request stuck on pending. A finished download that never imports is
usually a title mismatch, visible only when the queue query includes unknown items. Manga is separate, in Suwayomi: if
its WebView breaks after a Chromium bump, run `ldd` on the downloaded `libcef.so` and add the missing libraries to the
module.
