---
name: browser
description: "Read sites and search YouTube, TikTok, Reddit, LinkedIn via OpenCLI; drive Chrome through DevTools CLI. Not for desktop GUI."
---

### Strategy

Read websites and search social platforms with [OpenCLI](references/opencli.md) first; built-in web search omits their
lengths, counts and transcripts. Use managed Chrome DevTools for interactive tasks, the user's own session, or a page
OpenCLI cannot read. Keep the requested tool and mode throughout recovery. Never open a visible window, replace a user's
tab or borrow another worker; reuse the task's own page and worker. Native desktop input is for consent or window
selection only.

### Open a task page

For public work without visible interaction or logins, run `browser-task --headless URL`: it returns the owned page ID
and snapshot (headless Chrome has separate logins). For the user's session, attach to Chrome Global. On macOS run
`chrome-profile` first to list profiles and verified window IDs, and stop if the required window is missing or
unverified. Follow [connection and consent](references/connection-consent.md), then `browser-task --profile NAME URL`
with the verified display name. Check the signed-in account before editing, since the consent prompt does not identify
each tab's profile. For duplicate names use `chrome-profile --open-directory` with the exact listed directory, and match
the returned marker URL in `list_pages` before navigating. The native tab ID differs from a DevTools page ID. On
Hyprland, use the desktop skill to focus the existing window and send `Control+t`; if the window is missing, stop.

### Operate

Run `chrome-devtools` commands sequentially (`chrome-devtools <command> --help`). Click and fill using current snapshot
uids; refresh the snapshot after navigation or restart, since IDs and uids change, and check output for errors even on
exit zero. For a stale connection or empty page list, reconnect once through the consent procedure and report a denial or
unresolved failure; none of this permits probing OpenCLI. Navigate the owned task tab for links rather than opening a
window. Bring the owned page forward before recording (`select_page --bringToFront true` for a background headless page),
since background tabs may never produce a first frame, and stop recording before `chrome-devtools stop`. Read
[knowledge](references/knowledge.md) for virtualized threads and nested scrolling.

### Chrome Global and workers

Chrome Global is the user's real logged-in Chrome (`~/.config/chrome-global`, several account profiles); prefer it for
real accounts and bot-detecting sites (Google, banking, Cloudflare, PerimeterX), treat it as theirs, and never clobber
their open tab. It connects via `--autoConnect` and each new session raises Chrome's Allow prompt: never replace that
with an always-on debugging port or automation launch flags on the user's browser.

Reuse the task's worker for its lifetime, since reconnecting creates another grant; do not expose a debugging port,
change settings or keep workers across unrelated tasks. Serialize consent and commands within a worker; separate workers
may run concurrently on their own tabs. Stopping a worker disconnects attached Chrome and closes a worker-launched
headless browser, never the user's regular Chrome. A throttled background tab can delay rendering until visible.

A herdr pane, Rex pane or Codex thread owns its worker; subagents share their parent's. The completion hook closes that
owner's headless worker and keeps an attached one 30 minutes after the last browser call to preserve consent between
turns. A shell outside every pane shares one worker per user that no hook closes: stop it explicitly.
