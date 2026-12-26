---
name: browser
description: "Read websites and search YouTube, TikTok, Reddit, LinkedIn or Instagram through OpenCLI instead of built-in web search; control browser pages and Electron apps through Chrome DevTools CLI. Not for desktop capture, media, or other GUI."
---

### Strategy

Read websites and search social platforms with [OpenCLI](references/opencli.md) first; built-in web search omits their
lengths, counts and transcripts. Use managed Chrome DevTools for interactive tasks, the user's own session, or a page
OpenCLI cannot read.

Keep the requested tool and mode throughout recovery. Never open a visible window, replace a user's tab or borrow
another worker. Reuse the task's own page and worker when available. Use native desktop input only for consent or window
selection.

### Open a task page

For public work without visible interaction or existing logins, use `browser-task --headless URL`. It starts Chrome
DevTools and returns the owned page ID and snapshot. Headless Chrome has separate logins.

When another session holds headless Chrome, use `browser-task --blood URL` for public pages: a private Blood browser
that the same `chrome-devtools` commands drive. Each page can take 700 MB, so keep one open and run
`chrome-devtools stop` when done. Its security is unaudited, so never sign in or enter a secret there. It cannot read
files from the home folder.

For visible work, open tabs or the user's session, attach to Chrome Global. On macOS, run `chrome-profile` first.
Stop if the required window is missing or unverified. Follow [connection and consent](references/connection-consent.md)
to attach. Then run `browser-task --profile NAME URL` with the verified display name. Check the signed-in account
before editing. For Hyprland, ambiguous profiles or recording, read [Chrome target](references/chrome-target.md).

### Operate

Run `chrome-devtools` commands sequentially. Use the command's help for syntax. Click and fill using current snapshot
uids. Refresh the snapshot after navigation. Check output for errors even on exit zero. Read
[knowledge](references/knowledge.md) for virtualized threads or nested scrolling.

For a stale connection or empty page list, reconnect once using the consent procedure. Report a denial or unresolved
failure. Stop recording before `chrome-devtools stop` at task end.
