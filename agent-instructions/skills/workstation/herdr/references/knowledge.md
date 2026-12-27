### Views and server

Each attached client keeps its own workspace, tab and pane focus, but socket API requests bypass that: a workspace or
tab focus call over the CLI moves the human's view, not the caller's. A client moves its own view by typing the prefix
chord into its own pty. Create and agent-start verbs take a no-focus flag and are safe.

A rebuild installs the new herdr client but leaves the running server binary unchanged, so a newer client can send a
command the old server rejects as unknown. Compare the server's executable with the installed store path before calling
a command unsupported. Workspace, tab and pane ids survive live handoff; terminal ids rotate, so take a fresh snapshot
before controlling a pane.

### Chords

On a US layout the workspace-switch chord (prefix plus a shifted digit) is literally the close-tab or split-pane
character, with close-tab winning, and closing a workspace's only tab destroys the workspace and every agent in it.
Never type a non-digit character blind into a multiplexer whose keymap you do not own; unshifted prefix-plus-digit tab
switch is the only safe indexed chord.

The prefix right-hand side matches exact modifiers: a chord typed before control is released arrives as control plus the
letter, matches nothing, and silently leaves prefix mode, so it fails only intermittently. Give such an action both
spellings as an array. A letter whose control code owns a key (0x09 is a bare tab) cannot be covered.

### Panes and detection

A claude pane reads idle until its OSC title arrives, since Claude keeps its prompt box rendered while working and only
`osc_title_working` outranks idle. Claude writes that title only while `CLAUDE_CODE_DISABLE_TERMINAL_TITLE` is unset;
setting it breaks every claude pane's `agent_status` on the machine. herdr names a pane from the harness's own title:
never rename your pane or tab to advertise your work. `pane.report_agent` on a pane herdr has not detected, whose agent
has a detection manifest, answers ok and changes nothing; read `herdr agent explain` before writing any reporter.

A harness launched into a pane keeps text sent before its first frame but loses the return, so the message sits
unsubmitted, while herdr already names the agent. Wait for `agent_status` to read `idle`, not for the name. Reboot
resume is native but uses a fixed argument list, so a pane needing a different launcher still needs the fallback
manifest.
