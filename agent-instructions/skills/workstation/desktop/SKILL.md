---
name: desktop
description: Control native desktop apps, keyboard, mouse, screenshots, window recording, clipboard and media on macOS and Linux/Wayland.
---

### Rules

Never browse through computer use, even to reproduce a real click: pages belong to the `browser` skill. A PreToolUse
guard denies browser-targeted calls. Screenshot before typing into whatever window is focused, and never type secrets
into unverified windows.

On macOS use the `desktop-computer-use` MCP (`windows`, `open`, `view`, `act`); set `front: true` on a step only when
the user agrees, since it takes their focus and pointer. The agent host needs macOS Accessibility and Screen Recording
grants that installation cannot give. For macOS app traps read [knowledge](references/knowledge.md).

On Hyprland run `hypruse` from the shell (`hypruse VERB --help` is the ground truth). Start with `hypruse desktop`, act on
window addresses (`click_ui NAME --window ADDR`, `--window ADDR` on every `keyboard` call). Agents share `marks`
numbering, so run `marks` right before `click_ui --mark N`. A capture prints an image path and geometry: read that file.
Exit 3 is a final refusal to report, never to route around. Verify the visible result after every action. `hypruse
clipboard` needs `HYPRUSE_CLIPBOARD=1`.

### Linux scripts

`scripts/media-control.sh` (status, play, pause, toggle, next, previous, volume VALUE, list; `--player NAME`) drives MPRIS
on Linux and Music.app on macOS; it needs `DBUS_SESSION_BUS_ADDRESS`. Run `list` first when several players run; volume
is 0.0-1.0 with `+`/`-` for relative, and Brave and Chrome ignore MPRIS volume. `scripts/clipboard.sh read|write|watch`
(`watch` never in unattended one-shot automation), `scripts/keyboard.sh type|key` (wtype, XKB keysym names),
`scripts/mouse.sh click|move|scroll|drag` (ydotool, absolute pixels over the whole virtual display, screenshot first) and
`scripts/screenshot.sh [--region|--active] [--output PATH]` (grim; both flags need a user or a focused window) are older
helpers for sessions without hypruse. They need the compositor socket and fail silently from a container or SSH session.

### Window recording

On macOS `window-recording` saves one window as an MP4 that zooms on each click (`window-recording VERB --help`). Get the
ID from `windows`, then `start`, act, `stop`, which prints the path. Never raise the window or take the user's focus for
a take. `desktop-computer-use` draws its own clicks into the recording, so only act; the recorder does not see browser
tool clicks, so for each call `move`, `click`, then perform it. Coordinates are fractions of the whole window, title bar
included. A take can freeze on a busy machine and still report success without a `warning`: extract frames after each
action and look at them, and never use the video as the only QA proof. A high `largest_source_gap_ms` is only a hint.
Record a window with harmless content; `--blur` can leave large text readable, so hide secrets at their source.
