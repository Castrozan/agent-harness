---
name: history
---

### Search with git-history

Never loop `git log --grep` or `git log -G` for exploratory search: each call rescans the whole object store. Dump once,
then grep the dump. Skip this for targeted lookups: `git log -1 HEAD`, `git blame file`, `git show <hash>`.

Layer 1 is the default: `git-history dump`, then `git-history path` prints the file to search. It holds commit hash,
subject, body and every changed path per commit. Paths beat keywords: `modules/browser/` finds browser work even when the
message says "fix port conflict". Layer 2 holds full patches: `git-history dump --layer 2` then `git-history path --layer
2`. Use it when layer 1 falls short or you need the code change; search function names, variable names, config keys and
error messages, which appear in code but rarely in messages. Layer 3 is plain Git once you know the area: `git log --all
-- path/to/dir/`, `git log -L :functionName:file.ext`, `git log -S "exact_string" --all`.

Search broad first, with several keyword variants in one case-insensitive grep over the cached file, since the message,
path and diff may use different words (browser, chrome, cdp, playwright, devtools).

### Cache

Dumps live in `${XDG_CACHE_HOME:-$HOME/.cache}/git-history/`, are per repo, and refresh when HEAD changes or the file is
older than an hour. `git-history dump --force` refreshes by hand and `git-history info` shows cache status.
