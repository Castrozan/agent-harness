---
name: desktop
description: Control native desktop apps, keyboard, mouse, screenshots, window video recording, clipboard, and media on macOS and Linux/Wayland. Use for non-browser GUI interaction or local media.
---

### Native app computer use

Never browse through computer use, even to reproduce a real click: pages belong to the `browser` skill. A PreToolUse
guard denies browser-targeted calls; the rule also binds untargeted calls it cannot see.

On macOS, use the shared `desktop-computer-use` MCP: `windows` lists windows, `open` starts an app behind the others,
`view` shows controls with refs, and `act` performs several steps in one call and reports what changed. Prefer refs and
names over places, and use `look` only for what words do not show. The terminal or agent host needs macOS Accessibility
and Screen Recording grants; installation alone cannot grant them.

It works behind the user's windows. A pop-up menu still draws on screen. Set `front: true` on a step only when the user
agrees, because it takes their focus and pointer.

On Hyprland, run the `hypruse` CLI from the shell; `hypruse VERB --help` is the ground truth for flags. Start with
`hypruse desktop` and act on window addresses: `hypr` and `launch` for windows, `click_ui NAME --window ADDR` for a
named control, `--window ADDR` on every `keyboard` call. Agents share the `marks` numbering, so run `marks` right before
`click_ui --mark N`. A capture prints an image path and its geometry; read that file to see it. Exit 3 is a final
refusal to report, never to route around. Verify the visible result after every action.

### Cross platform capability routing

For full, region, or active-window screenshots, read [screenshot](references/screenshot.md). For clipboard read, write,
or watch, read [clipboard](references/clipboard.md); watch is Linux-only. For playback and volume through MPRIS on Linux
or system audio and Music.app on macOS, read [media control](references/media-control.md).

### Window video routing

To record a demo or evidence video of a macOS window, read [window recording](references/window-recording.md).

### Linux wayland capability routing

For keyboard input through wtype, read [keyboard](references/keyboard.md). For mouse clicks, movement, scrolling, or
dragging through ydotool, read [mouse](references/mouse.md).

### Macos debugging routing

For macOS desktop traps that cost real debugging: window and application queries that report confidently wrong state,
accessibility under-reporting, Hammerspoon probe pitfalls, applications that rewrite their own settings, and the absence
of screen capture over SSH; read [knowledge](references/knowledge.md).
