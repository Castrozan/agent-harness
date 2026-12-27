---
name: desktop
description: Control native desktop apps, keyboard, mouse, screenshots, window recording, clipboard and media on macOS and Linux/Wayland.
---

### Rules

Never browse through computer use, even to reproduce a real click: pages belong to the `browser` skill. A PreToolUse
guard denies browser-targeted calls and also binds untargeted calls it cannot see. Screenshot before typing into
whatever window is focused, and never type secrets into unverified windows.

On macOS use the `desktop-computer-use` MCP (`windows`, `open`, `view`, `act`). It works behind the user's windows; set
`front: true` on a step only when the user agrees, because it takes their focus and pointer. The agent host needs
macOS Accessibility and Screen Recording grants; installation alone cannot grant them. For macOS traps read
[knowledge](references/knowledge.md).

On Hyprland run `hypruse` from the shell; `hypruse VERB --help` is the ground truth. Start with `hypruse desktop`, act
on window addresses (`hypr` and `launch` for windows, `click_ui NAME --window ADDR` for named controls, `--window ADDR`
on every `keyboard` call). Agents share `marks` numbering, so run `marks` right before `click_ui --mark N`. A capture
prints an image path and geometry: read that file to see it. Exit 3 is a final refusal to report, never to route
around. Verify the visible result after every action. `hypruse clipboard` needs `HYPRUSE_CLIPBOARD=1`.

### Linux helper scripts

Wayland-only except where noted; they need the compositor socket (the scripts set `WAYLAND_DISPLAY=wayland-1` and
`XDG_RUNTIME_DIR` but fail silently from a container or SSH session without it). `scripts/clipboard.sh read|write|watch
[--type MIME]` (watch runs until interrupted; never in unattended one-shot automation). `scripts/keyboard.sh type
"text"` or `key "ctrl+s"` through wtype: key names are XKB keysyms (common aliases are normalized), it does not work in
X11 or headless sessions, and browser typing belongs to the browser skill. `scripts/mouse.sh click X Y [--button
left|right|middle] [--double]`, `move`, `scroll DIRECTION [AMOUNT]`, `drag X1 Y1 X2 Y2` use ydotool with absolute
pixels from the top-left of the virtual display spanning all monitors, work on X11 too, and need the user in the
`input` group or ydotoold as root; screenshot first, never click blindly.

`scripts/screenshot.sh [--region|--active] [--output PATH]` uses grim: `--region` is interactive slurp and `--active`
fails without a focused window, so neither suits unattended runs. `scripts/media-control.sh` (status, play, pause,
toggle, next, previous, volume VALUE, list; `--player NAME`) drives MPRIS on Linux or Music.app and system audio on
macOS. It needs `DBUS_SESSION_BUS_ADDRESS`, which containers without D-Bus lack. Run `list` first when several players
run; volume is 0.0-1.0 with `+`/`-` prefix for relative; Brave and Chrome ignore MPRIS volume, so use system volume.

### Window recording

On macOS `window-recording` saves one window as an MP4 that zooms on each click; `window-recording VERB --help` owns
the flags. Get the ID from `windows`, then `start`, act, `stop`, which prints the saved path. The window may stay behind
others: never raise it or take the user's focus for a take. `desktop-computer-use` draws its own clicks into the
recording of the window it works in, so only act. The recorder does not see browser tool clicks: for each, call `move`,
then `click`, then perform the action. Coordinates are fractions of the whole window, title bar included, so page viewport fractions land too high until you
add that offset.

A take can freeze for a moment on a busy machine and still report success without a `warning`: extract frames after
each action and look at them before presenting, and never use the video as the only proof for QA. A high
`largest_source_gap_ms` is only a hint, since a still window also raises it. Record a window with harmless content;
`--blur` can leave large text readable, so hide secrets at their source.
