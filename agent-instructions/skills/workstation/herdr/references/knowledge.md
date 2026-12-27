### Views and the CLI

herdr keeps each attached client's workspace, tab and pane focus independent, and the fork no longer owns that
behavior. Socket API requests bypass per-client isolation, so a workspace or tab focus call over the CLI moves the
foreground human's view rather than the caller's. A client that needs to move its own view types the prefix chord into
its own pty. Creation is already safe: create and agent-start verbs take a no-focus flag.

A rebuild installs the new herdr client and reloads config while leaving the running server binary unchanged, so a newer
client can send a command the old server rejects as unknown. Compare the running server's executable with the installed
Nix store path before calling a command unsupported or an update active. Live handoff preserves pane processes but
disconnects attached clients; it is not rebuild-safe replacement.

### Chords

The workspace-switch binding is the prefix plus a shifted digit, and on a US layout those are literally the close-tab and
split-pane characters, with close-tab winning. Closing the only tab of a workspace destroys the workspace and every
agent in it. Never type a non-digit character blind into a multiplexer whose keymap you do not own; the unshifted
prefix-plus-digit tab switch is the only safe indexed chord.

The prefix right-hand side matches on exact modifier equality. A chord typed before the finger leaves control arrives as
control plus the letter, matches nothing, and leaves prefix mode silently without reaching the pane, so it fails only
intermittently. Give such an action both spellings as an array. A letter whose control code owns a key of its own is
uncoverable (the host input parser reads 0x09 as a bare tab).

Terminal ids rotate across live handoff while workspace, tab and pane ids stay stable. A consumer that cached a terminal
id must take a fresh snapshot after handoff before controlling the pane.

### Panes and detection

After a full-screen TUI is killed without restoring the terminal, the `pane run` bracketed-paste framing wedges: the
trailing return is swallowed as a newline inside the paste and the buffer grows into one multi-line input. Drive such a
pane with the agent-send verb plus a separate carriage return.

A claude pane reads idle until its OSC title arrives: Claude Code keeps its prompt box rendered while working, so only
the `osc_title_working` rule outranks the idle rule. Claude writes that title only while `CLAUDE_CODE_DISABLE_TERMINAL_TITLE`
is unset; setting it costs every claude pane's `agent_status` on the machine. A pane also names itself from the title its
harness wrote: never rename your own pane or tab to advertise your work. `tab.rename` with an empty label clears a custom
name. Workspace labels stay the human's.

`pane.report_agent` on a pane herdr has not detected, whose agent carries a detection manifest, answers ok and changes
nothing; a hook pushing state cannot compensate for a detector that reads the rendering wrong. Read `herdr agent explain`
for the winning rule and per-region evidence before writing any reporter.

A harness relaunched into a pane drops what you type before its first frame, and herdr names the agent from the process
the instant it starts, so a wait on agent or status can be satisfied while the pane is still a shell that spills the
text. The one readiness signal is the pane's own output: the resume command takes the terminal off the shell, then the
screen repaints at least once and goes quiet. Measure the quiet window from the first repaint, not from the resume
command.

Surviving a reboot is native: the server persists each pane's working directory and agent session and replays the
harness resume command, using a fixed argument list, so a pane needing a different launcher still needs the fallback
manifest. A pane's agents read no display variable the server never had: the server starts before the compositor imports
`WAYLAND_DISPLAY`, `DISPLAY` and `XAUTHORITY`, so panes inherit that gap until the interactive bash rc repairs it. In a
pane that missed the repair, clipboard-image paste fails as if input were rejected; Claude reads images through
`wl-paste` and `xclip`. Do not rely on `remote_image_paste`.
