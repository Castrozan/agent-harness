---
name: browser
description: "Read sites and search YouTube, TikTok, Reddit, LinkedIn, Instagram through OpenCLI; drive Chrome via DevTools CLI. Not for desktop GUI."
---

### Strategy

Read websites and search social platforms with [OpenCLI](references/opencli.md) first; built-in web search omits their
lengths, counts and transcripts. Use managed Chrome DevTools for interactive tasks, the user's own session, or a page
OpenCLI cannot read. Keep the requested tool and mode throughout recovery. Never open a visible window, replace a user's
tab or borrow another worker. Reuse the task's own page and worker. Use native desktop input only for consent or window
selection.

### Open a task page

For public work without visible interaction or existing logins, run `browser-task --headless URL`: it starts Chrome
DevTools and returns the owned page ID and snapshot. Headless Chrome has separate logins. For visible work or the user's
session, attach to Chrome Global. On macOS run `chrome-profile` first to list profiles and verified window IDs; stop if
the required window is missing or unverified. Follow [connection and consent](references/connection-consent.md) to
attach, then `browser-task --profile NAME URL` with the verified display name. Check the signed-in account before
editing, since the consent prompt does not identify the profile of every tab. Directory names can refer to a different
profile: for duplicate names use `chrome-profile --open-directory` with the exact listed directory, and match the
returned marker URL in `list_pages` before navigating. The native tab ID is distinct from a DevTools page ID.

On Hyprland, ambiguous profiles or recording are covered by the desktop skill: focus the existing window and send
`Control+t`. Keep site interactions on DevTools when the user requires it; for ordinary links that would open a separate
window, navigate the owned task tab.

### Operate

Run `chrome-devtools` commands sequentially (`chrome-devtools <command> --help` for syntax). Click and fill using
current snapshot uids, and refresh the snapshot after navigation and after a restart, since IDs and uids change. Check
output for errors even on exit zero. Read [knowledge](references/knowledge.md) for virtualized threads and nested
scrolling. For a stale connection or empty page list, reconnect once using the consent procedure and report a denial or
unresolved failure; none of these permits probing OpenCLI. Stop recording before `chrome-devtools stop` at task end.

For a recording, bring the owned page forward first (`select_page --bringToFront true` for a background headless page);
background tabs may never produce a first frame.

### Chrome Global and workers

Chrome Global is the user's real logged-in everyday Chrome (`~/.config/chrome-global`, multiple account profiles). Prefer
it for actual accounts or bot-detecting sites (Google, banking, Cloudflare or PerimeterX), treat it as the user's own,
and never clobber their open tab. It connects via `--autoConnect` and each new session raises Chrome's Allow prompt: do
not replace that with an always-on debugging port or automation launch flags on the user's browser.

Reuse the current task's worker for its lifetime, because reconnecting creates another grant. Do not expose a debugging
port, change settings or retain workers across unrelated tasks. Serialize connection consent and commands within a
worker; separate workers may run concurrently on their own tabs. The CLI uses an MCP worker while a task is active;
stopping it disconnects attached Chrome and closes a worker-launched headless browser, never the user's regular Chrome.
Headless removes interruptions but still renders; a throttled attached background tab can delay rendering until visible.

A herdr pane, a Rex pane or a Codex thread owns its worker, so separate sessions drive their own tabs of one Chrome at
once and stopping one leaves the others connected. Subagents share their parent's worker. The completion hook closes
that owner's headless worker and keeps an attached one for 30 minutes after the last browser call to preserve consent
between turns. A shell outside every pane shares one worker per user that no hook closes; stop it explicitly at
completion.
