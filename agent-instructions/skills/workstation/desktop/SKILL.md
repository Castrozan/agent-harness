---
name: desktop
description: Control native apps, mouse, keyboard, media; screenshots, recording.
---

### Tools

Pages belong to the `browser` skill, even to reproduce a real click. Never type secrets. On macOS use the
`desktop-computer-use` MCP; `front: true` takes the user's focus, so ask first. On Hyprland use `hypruse VERB --help`:
start with `hypruse desktop`, act on window addresses, and run `marks` right before `click_ui --mark N`, since agents
share the numbering. Exit 3 is a refusal, not something to route around. `scripts/media-control.sh` drives players on
both.

`window-recording VERB --help` records one macOS window without raising it. It cannot see browser tool clicks, so
`move`, `click`, then act. A take can freeze and still report success: extract frames and look.

A Mac over SSH cannot capture rendered windows, and a macOS window list includes one empty window per Space. Hold
Hammerspoon timers in a global or they are collected.
