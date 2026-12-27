### Connecting

Confirm a suitable Chrome Global window exists, read `chrome-devtools connect --help`, and run `connect` to verify a
task-owned connection within a deadline. Keep the worker across task steps: its existing CDP transport avoids repeated
grants, while a dropped attached transport fails without a new grant even while the worker runs. Restart it through
`connect`. Chrome's remote debugging setting remains user-controlled; keep its settings and launch flags intact so
consent stays required. If debugging is disabled, ask the user to enable it.

Chrome prompts for every new session, so run `chrome-devtools connect --prepare`, then
`chrome-devtools connect --approve-once TOKEN` with the token it prints; the native helper accepts the prompt and the
command prints the page list. Never open, raise or click Chrome for the prompt. On macOS Chrome brings itself forward
when it prompts; the helper gives focus straight back to the user's app and presses Allow through accessibility without
the pointer.

Never block the agent on `connect` or `list_pages`, or retry in a loop. Consent is serialized; established workers
operate concurrently on separate owned tabs. The wrapper rejects overlapping commands within one worker. On failure it
cancels the request and cleans only its own worker: inspect any cleanup error before retrying. After a stale connection
or empty page list, inspect the failure and use one scoped reconnect when a suitable Chrome Global window exists.

### Native helper

`connect --prepare` identifies the current managed Chrome process and window without requesting debugging access.
Tokens expire after one minute and are consumed before native interaction, so prepare a fresh one per attempt. The
helper supports the exact English Chrome warning on one visible, non-fullscreen Chrome Global window under Hyprland at
display scale one, and on macOS only the Chrome process holding the Chrome Global profile with at least one open window;
the terminal or agent host needs the Accessibility grant there. It verifies executable, profile, process lifetime,
geometry, complete warning and button labels before one click. A pre-existing dialog, changed layout, competing
operation, or user focus or cursor movement fails closed. It uses a temporary input daemon with existing uinput
permission; do not add permissions or enable a daemon when preparation fails. Ambiguous layouts use `--manual-once`.

Start the bounded helper before the DevTools request; the managed `connect` enforces that order. Run it through an
execution tool with a short initial yield so other tools stay available, observe the same process until completion, and
never launch another attached connection while it is pending. It restores focus and cursor when they remain under its
control, stops its temporary input daemon, and exits. The granted worker remains task-owned until normal cleanup. A
worker restart, dropped transport or task change needs a new grant. If the helper fails, inspect the reported target and
cleanup state before another attempt; never blindly click fixed screenshot coordinates.

### Failed attempts

A cold `connect` without `--approve-once` or `--manual-once` fails before requesting access. With `--manual-once` on
Hyprland, handle the same bounded grant yourself; on macOS report the helper's error instead. The Hyprland helper
dismisses its fresh pending dialog on failure only while target, focus and cursor remain under its control; user
movement aborts dismissal. If cleanup reports a pending dialog, cancel it manually before another attempt.
