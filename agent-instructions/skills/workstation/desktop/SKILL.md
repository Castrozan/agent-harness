---
name: desktop
description: Control native apps, mouse, keyboard, media; screenshots, recording.
---

### Tools

Pages belong to the `browser` skill, even to reproduce a real click. On macOS use the `desktop-computer-use` MCP.
`front: true` takes the screen, so it is refused while Lucas types: run `scripts/wait-until-away.sh` in the background
and do it when that ends, never ask him to. `scripts/media-control.sh` drives players on macOS and Hyprland.

On Hyprland start with `hypruse desktop`, and run `marks` right before `click_ui --mark N`, since agents share the
numbering. Exit 3 is a refusal, not something to route around.

`window-recording` records one macOS window without raising it. It cannot see browser tool clicks, so `move`, `click`,
then act. Extract frames and look: a take can freeze and still report success. A Mac over SSH cannot capture rendered
windows. Hold Hammerspoon timers in a global or they are collected.
