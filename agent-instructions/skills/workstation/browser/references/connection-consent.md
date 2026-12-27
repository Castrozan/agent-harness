### Connecting

Confirm a suitable Chrome Global window exists, read `chrome-devtools connect --help`, and run `connect` to verify a
task-owned connection within a deadline. Keep the worker across steps: its CDP transport avoids repeated grants, while a
dropped attached transport fails without a new grant even with the worker running, so restart through `connect`. Keep
Chrome's remote debugging setting and launch flags intact so consent stays required; if debugging is disabled, ask the
user to enable it.

Chrome prompts for every new session: run `chrome-devtools connect --prepare`, then
`chrome-devtools connect --approve-once TOKEN` with the token it prints. The native helper accepts the prompt and the
command prints the page list. Never open, raise or click Chrome for the prompt. On macOS Chrome brings itself forward
when it prompts; the helper returns focus to the user's app and presses Allow through accessibility, without the pointer.

Never block the agent on `connect` or `list_pages`, or retry in a loop. Consent is serialized; the wrapper rejects
overlapping commands within one worker. On failure it cancels the request and cleans only its own worker: inspect any
cleanup error before retrying, and after a stale connection use one scoped reconnect while a suitable window exists.

### Native helper

Tokens expire after one minute and are consumed before native interaction, so prepare a fresh one per attempt. The helper
supports the exact English Chrome warning on one visible, non-fullscreen Chrome Global window under Hyprland at display
scale one, and on macOS only the Chrome process holding the Chrome Global profile with an open window (the terminal or
agent host needs the Accessibility grant). It verifies executable, profile, process lifetime, geometry, warning and
button labels before one click; a pre-existing dialog, changed layout, competing operation, or user focus or cursor
movement fails closed. It uses a temporary input daemon with existing uinput permission: do not add permissions or
enable a daemon when preparation fails.

Start the bounded helper before the DevTools request (managed `connect` enforces that order), run it through an
execution tool with a short initial yield so other tools stay available, and never launch another attached connection
while it is pending. The granted worker stays task-owned until normal cleanup; a worker restart, dropped transport or
task change needs a new grant. If the helper fails, inspect the reported target and cleanup state before another
attempt, and never blindly click fixed screenshot coordinates.

A cold `connect` without `--approve-once` or `--manual-once` fails before requesting access. `--manual-once` is for
ambiguous layouts: on Hyprland handle the same bounded grant yourself; on macOS report the helper's error instead. If
cleanup reports a pending dialog, cancel it manually before another attempt.
