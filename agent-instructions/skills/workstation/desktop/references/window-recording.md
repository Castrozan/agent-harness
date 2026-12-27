---
name: window-recording
description: Record a macOS window to MP4 with click zooms.
---

### Recording a window

On macOS, `window-recording` saves one window as an MP4 that zooms on each click; `window-recording VERB --help` owns
the flags. Get the ID from `windows`, then `start`, act, and `stop`, which prints the saved path. The window may stay
behind others, so never raise it or take the user's focus for a take.

### Drawing the clicks

The `desktop-computer-use` MCP draws its own clicks into the recording of the window it works in, so only act.

The recorder does not see browser tool clicks. For each one, call `move`, then `click`, then perform the action.
Coordinates are fractions of the whole window, title bar included; fractions of a page viewport land too high until
you add that offset.

### Checking the take

A take can freeze for a second or more on a busy machine and still report success with no `warning`. Extract frames
after each action and look at them before presenting the video, and never use it as the only proof for QA. A high
`largest_source_gap_ms` is only a hint, because a still window also raises it.

### Keeping secrets out

Record a window with harmless content. `--blur` can leave large text readable, so hide secrets at their source.
