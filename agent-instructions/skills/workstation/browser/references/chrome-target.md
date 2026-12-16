### Tool selection

`SKILL.md` owns browser-tool selection: Chrome DevTools first, explicit user tool choice binding, and OpenCLI eligible
only as its defined last resort. This file explains why the Chrome target has consent, concurrency, and tab-safety
constraints; it does not broaden fallback eligibility.

### Stealth cdp target chrome global

The attached target is the managed `chrome-devtools` CLI pointed at the Chrome Global user-data directory
(`~/.config/chrome-global`), which can contain multiple account profiles with separate cookies, logins, and extensions.
Prefer it when the task needs the user's actual everyday accounts or hits a bot-detecting site (Google, banking,
anything behind Cloudflare or PerimeterX). It is the user's real logged-in session, so treat it as the user's own and
never clobber the open tab.

### Tab placement

If the task needs a specific account, match it to the profile names in `~/.config/chrome-global/Local State` and select
that profile's existing window. Otherwise use the frontmost existing Chrome Global window. On macOS, confirm Chrome is
running before using `osascript` and create the tab in the chosen Chrome window by ID. On Hyprland, use the desktop
skill to focus the chosen window and send `Control+t` there. If the window is absent, follow the
[window rule](../SKILL.md#browser-windows).

Return to DevTools, enumerate pages, and identify and snapshot the tab you opened. Verify the signed-in account on the
task tab before editing because the consent prompt does not identify the profile of every accessible tab. Keep site
interactions on DevTools when the user requires it. For ordinary links that would open a separate window, navigate the
owned task tab to the link destination.

### Chrome devtools is stealth by consent

The attached worker connects via `--autoConnect` to the user's normally launched Chrome and retains its profile,
cookies, logins and extensions. Each new session raises Chrome's Allow prompt; do not replace it with an always-on
debugging port or automation launch flags on the user's browser.

### Chrome devtools consent ownership

Reuse the current task's worker for its lifetime; reconnecting creates another grant boundary. Chrome's supported
`--autoConnect` flow requests permission for each new session. Do not expose a debugging port, change settings, or
retain workers across unrelated tasks to avoid that boundary. See [connection consent](connection-consent.md).

Serialize connection consent and commands within each worker. Separate workers can operate concurrently on their own
tabs. Connection verification has a deadline and runs detached from the agent's tool call. The bounded helper must be
ready before the DevTools call that can wait on Allow; starting it afterwards can leave the agent unable to act. A
timeout cancels this attempt and cleans its worker rather than retrying consent.

### Worker lifetime and performance

The CLI uses an MCP worker internally while a task is active. Stopping that worker disconnects attached Chrome and
closes a worker-launched headless browser. It does not close the user's regular Chrome. Keep the connection across steps
within a task, then stop it; reconnecting for every command adds startup and consent overhead.

Measure complete workflows and separate cold startup, warm commands, rendering waits and active memory. Headless removes
desktop interruptions but still runs Chrome's rendering engine. Native background throttling can delay an attached tab's
rendering or recording until the tab is visible.

### OpenCLI tradeoffs

OpenCLI runs a separate persistent-profile Chrome with none of the user's real-browser logins. It can satisfy eligible
isolated work after Chrome DevTools recovery fails. It cannot substitute for an explicitly requested Chrome DevTools
session or authenticated work that depends on the real profile. `SKILL.md` owns the last-resort gate;
[OpenCLI](opencli.md) owns the workflow after that gate passes.
