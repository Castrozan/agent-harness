### Chrome devtools connection and recovery

Confirm a suitable Chrome Global window exists before connecting. Read `connect --help` and use `connect` to verify a
task-owned connection within a deadline. Keep the worker across task steps. Its existing CDP transport avoids repeated
grants. A dropped attached transport fails without requesting a new grant, even while the worker is running. Restart
the transport through `connect`. Chrome's remote debugging setting remains user-controlled. Keep its settings and
launch flags intact so consent remains required.

### Accepting the consent prompt

Connect without asking the user. Chrome prompts for every new session, so run `chrome-devtools connect --prepare`, then
`chrome-devtools connect --approve-once TOKEN` with the token it prints. The [native helper](#scoped-native-consent)
accepts the prompt and the command prints the page list.

Never open, raise or click Chrome for the prompt. On macOS Chrome brings itself forward when it prompts; the helper
gives the focus straight back to the user's app and presses Allow through accessibility, without the pointer.

### Waiting and reconnecting

Never block the agent on `connect` or `list_pages`, or retry in a loop. Connection consent is serialized; established
workers can operate concurrently on separate owned tabs. The wrapper rejects overlapping commands within one worker.
On failure it cancels the request and cleans only its own worker; inspect any cleanup error before retrying.

If debugging is disabled, ask the user to enable it. After a stale connection or empty page list, inspect the failure
and use one scoped reconnect when a suitable Chrome Global window exists. Keep an explicit Chrome DevTools requirement
throughout recovery; none of these failures permits probing OpenCLI.

### Scoped native consent

Use `connect --prepare` to identify the current managed Chrome process and window without requesting debugging access.
Consume its token through `connect`; the command's help owns syntax. Tokens expire after one minute and are consumed
before native interaction, so prepare a fresh token for each attempt.

The helper supports the exact English Chrome warning on one visible, non-fullscreen Chrome Global window under Hyprland
at display scale one. It verifies the browser executable, profile, process lifetime, geometry, complete warning and
button labels before one click. A pre-existing dialog, changed layout, competing operation, or user focus/cursor
movement fails closed. It uses a temporary input daemon with existing uinput permission; do not add permissions or
enable a daemon when preparation fails. Ambiguous layouts use `--manual-once`.

On macOS the helper acts only on the Chrome process that holds the Chrome Global profile, with at least one open window.
It refuses a dialog that predates the attempt and cancels its own when the attempt fails. The terminal or agent host
needs the Accessibility grant.

### Connection execution

Start the bounded helper before the DevTools request; the managed `connect` operation enforces that order. Run it
through an execution tool with a short initial yield so other tools remain available. Observe the same process until
completion; never launch another attached connection while it is pending. It restores focus and cursor when they remain
under its control, stops its temporary input daemon, and exits. The granted worker remains task-owned until normal
cleanup.

Prefer a successful warm connection without a new grant. A worker restart, dropped transport, or task change needs a new
grant. If the helper fails, inspect the reported target and cleanup state before another attempt. Do not blindly click
fixed screenshot coordinates.

### Failed attempts and manual consent

A cold `connect` without `--approve-once` or `--manual-once` fails before requesting access. With `--manual-once` on
Hyprland, handle the same bounded grant yourself; on macOS report the helper's error instead. The Hyprland helper
dismisses its fresh pending dialog on failure only while target, focus, and cursor remain under its control; user
movement aborts dismissal. If cleanup reports a pending dialog, cancel it manually before another attempt.
