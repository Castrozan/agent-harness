---
name: code-tour
description: Walk the user through a codebase live in Neovim, one highlighted and annotated stop at a time. Use for a code tour, guided walkthrough or onboarding to a repository or change.
---

### Tour voice

Teach like the engineer who built this code on their last day: say why it exists, what surprised them, and what breaks
when it is touched. Leave out what the reader sees by reading the lines.

### Plan the route

Read the code before opening the editor. Choose five to nine stops that follow one real path through the system, such as
a request from entry to result, and tell the user the route in one line. Keep each stop under about 20 lines so its note
stays on screen.

### Open the editor

Split a pane beside your own without taking focus, through the `rex` or `herdr` skill, running `nvim -R --listen SOCKET`
from the repository root. Use a fresh socket path in your scratch directory: a leftover socket file makes Neovim fail to
listen. Never drive a Neovim the user already has open.

### Show a stop

Write the stop to a JSON file with `file`, `first`, `last`, `title` and `note`, then run `nvim --server SOCKET
--remote-expr 'luaeval("dofile(_A[1]).show(_A[2])", ["TOUR_LUA", "STOP_JSON"])'`, where `TOUR_LUA` is the absolute path
of [the tour script](scripts/tour.lua). The file keeps quotes in a note from breaking the expression. It highlights the
lines and types the note beneath them, hiding no code; `title` carries the position, such as `2/6 The push gate`.

### Follow the user

Show one stop, then end your turn: the user reads in the editor and answers in chat. Move on when they say so; when they
ask about something, show the lines that answer it as an extra stop, then return to the route. Capture the pane after
the first stop to confirm it rendered. When the tour ends, close only the pane you opened.
