---
name: browser
description: "Control browser pages and Electron apps through Chrome DevTools CLI or eligible OpenCLI workflows. Not for desktop capture, media, or other GUI."
---

### Strategy

Use the managed `chrome-devtools` CLI for interactive browser tasks. It attaches to Chrome Global with the user's
existing logins. When the user names Chrome DevTools, CDP, or the browser harness, that choice is binding: stay on
Chrome DevTools and never invoke, inspect, restart, or configure OpenCLI. A stale connection, zero attached pages, a
blocking consent prompt, "Could not connect to Chrome," or another recoverable tool error starts the recovery workflow
below; none permits a tool switch. Computer use never drives a browser except for the consent click below; `click`
already dispatches real input, so reproducing a user's click needs no native pointer.

OpenCLI is eligible only as the last resort when every recovery step has failed, Chrome DevTools remains unavailable,
the user did not require Chrome DevTools, and an isolated browser profile can satisfy the task. Otherwise report the
blocked Chrome DevTools requirement instead of silently substituting another browser.

Read [OpenCLI](references/opencli.md) for site commands and eligible isolated workflows. [chrome
target](references/chrome-target.md) explains the Chrome target's constraints.

Use OpenCLI site adapters for repeatable site reads when an isolated profile meets the request; this does not broaden
eligibility for generic browser fallback. Read [OpenCLI](references/opencli.md) for job ownership and adapter
development.

### Browser windows

Open every visible task tab in an existing browser window. Never create a browser window to open a tab, including
during startup, profile selection, recovery, or fallback. Reuse an owned tab when available. If no suitable window
exists, use headless only when the requested tool, account, and interaction requirements allow it. Otherwise report
the missing window as the blocker. For attached Chrome, follow the
[tab placement procedure](references/chrome-target.md#tab-placement).

### Worker ownership

Read `chrome-devtools --help` and each command's help for syntax. The plugin also carries the executable at
`native/browser/chrome-devtools`. Use `connect` for attached startup and `start --headless` for isolated work. Reuse the
current task's worker before starting another. Prefer `start --headless` when existing logins, open tabs, and visible
interaction are unnecessary; headless does not inherit the user's current logins. Never borrow another task's worker or
change its ownership identifier.

Keep one worker for a browser task and run `stop` when finished. The completion hook closes headless workers owned by
the current Herdr pane or Codex thread. It closes an attached worker only after 30 minutes without a browser tool call,
so Chrome's consent survives between turns. Outside those contexts, explicit `stop` is required. A fresh worker discards
page IDs and snapshot refs, so enumerate pages and take a fresh snapshot before continuing an earlier task.

CLI tool failures can print `Error:` while exiting successfully. Read the tool output and verify the resulting browser
state instead of treating exit status alone as success.

### Chrome devtools connection and recovery

Confirm a suitable Chrome Global window exists before connecting. Read `connect --help` and use `connect` to verify a
task-owned connection within a deadline. Keep the worker across task steps. Its existing CDP transport avoids repeated
grants. A dropped attached transport fails without requesting a new grant, even while the worker is running. Restart
the transport through `connect`. Chrome's remote debugging setting remains user-controlled. Keep its settings and
launch flags intact so consent remains required.

Connect without asking the user. Start the attempt detached, because a backgrounded tool call can block until the
command exits: `launch-command-detached-into-new-session <log> chrome-devtools connect --manual-once --timeout 30`.
While it waits, accept Chrome's "Allow remote debugging?" prompt yourself through the `desktop` skill: screenshot the
screen, locate the prompt's Allow button, click it, then read the log for the page list.

Chrome prompts for every new session, so a silent success means someone else clicked Allow. On macOS Chrome keeps the
prompt out of accessibility and screen capture. Find its window with `list_windows` by that title. Then `left_click`
Allow with `focus_strategy` none at 64 points left of the window's right edge and 32 above its bottom edge. Read
[connection consent](references/connection-consent.md) for the Hyprland native helper alternative.

Never block the agent on `connect` or `list_pages`, or retry in a loop. Connection consent is serialized; established
workers can operate concurrently on separate owned tabs. The wrapper rejects overlapping commands within one worker.
On failure it cancels the request and cleans only its own worker; inspect any cleanup error before retrying.

If debugging is disabled, ask the user to enable it. After a stale connection or empty page list, inspect the failure
and use one scoped reconnect when a suitable Chrome Global window exists. Keep an explicit Chrome DevTools requirement
throughout recovery; none of these failures permits probing OpenCLI.

### Chrome devtools operation

Once connected, select a tab you own or open a fresh task tab in the chosen existing window and discover it in DevTools.
Use `new_page` with `--background true` only in headless mode. In attached Chrome, `new_page` cannot target a specific
window. Use `navigate_page` only on an owned task tab because it replaces the tab's content.

Take a snapshot for uid refs and use them to click and fill. Save screenshots to a file and inspect them with the image
viewer.

### Tips

Always take a fresh snapshot after navigation because uids change between snapshots. Prefer snapshots over screenshots.
Each attached worker needs its own Allow. Keep commands sequential within that worker and use only tabs you own.

Start attached recording only after bringing the owned target tab forward; background tabs can wait indefinitely for
their first frame. Headless recording needs no desktop focus. Stop recording before stopping its worker.

In headless mode, activate an owned background tab with `select_page --bringToFront true` before input or recording.
Background rendering throttling can otherwise make input time out; activation inside headless Chrome shows no window.

### Knowledge

For traps that cost real debugging, read [knowledge](references/knowledge.md). It covers threads that virtualize their
middle out of the DOM so a one-shot query silently returns a partial read. It covers pages that scroll inside a
container rather than the window. It also covers why an authenticated site needs the real browser target.
