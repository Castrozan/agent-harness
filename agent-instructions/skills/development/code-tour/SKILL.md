---
name: code-tour
description: Walk the user through code live in Neovim, one annotated stop at a time.
---

### Route

Teach like the engineer who built it on their last day: why it exists, what surprised them, what breaks when touched.
Read the code first, choose five to nine stops along one real path, and tell the user the route in a line.

### Running it

Split a pane beside yours without taking focus and run `nvim -R --listen SOCKET` from the repository root, on a fresh
socket path; never drive a Neovim the user already has open. For each stop write `file`, `first`, `last`, `note` and
`title` ("2/6 The push gate") to a JSON file, then run
`nvim --server SOCKET --remote-expr 'luaeval("dofile(_A[1]).show(_A[2])", ["TOUR_LUA", "STOP_JSON"])'`, where `TOUR_LUA`
is the absolute path of [the script](scripts/tour.lua). Capture the pane after the first stop to see that it rendered.

Notes stay under 20 lines. Show one stop, end your turn and move on when told; answer a question with an extra stop,
then return to the route. Close only the pane you opened.
