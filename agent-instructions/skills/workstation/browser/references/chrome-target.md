### Tool selection

Follow the [browser strategy](../SKILL.md#strategy) for tool selection and recovery.

### Stealth cdp target chrome global

The attached target is the managed `chrome-devtools` CLI pointed at the Chrome Global user-data directory
(`~/.config/chrome-global`), which can contain multiple account profiles with separate cookies, logins, and extensions.
Prefer it when the task needs the user's actual everyday accounts or hits a bot-detecting site (Google, banking,
anything behind Cloudflare or PerimeterX). It is the user's real logged-in session, so treat it as the user's own and
never clobber the open tab.

### Tab placement

On macOS, run `chrome-profile` to list profiles and verified window IDs. Match the display name to the requested
account. Directory names can refer to a different profile. For duplicate names use
`chrome-profile --open-directory` with the exact listed directory after connecting. Match the returned marker URL in
`list_pages` before navigating. The native tab ID is distinct from a DevTools page ID.

When any profile works, use the frontmost verified window. On Hyprland use the desktop skill to focus the required
existing window and send `Control+t` there. If the window is missing, follow the
[window rule](../SKILL.md#open-a-task-page).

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

### Worker ownership

A herdr pane, a Rex pane or a Codex thread owns its worker, so separate sessions drive their own tabs of one Chrome at
once and stopping one leaves the others connected. Subagents share their parent's worker. The completion hook closes
that owner's headless worker and keeps an attached one for 30 minutes after the last browser call to preserve consent
between turns. A shell outside every pane shares one worker per user that no hook closes.

Explicitly stop the worker at completion. After a restart enumerate pages and refresh snapshots because IDs and uids
can change.

### Recording

Bring the owned target page forward before starting a recording. Background tabs may never produce a first frame.
Stop recording before stopping the worker. For a new background headless page use `select_page --bringToFront true`
before input or recording. Activation inside headless Chrome shows no window.
