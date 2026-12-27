---
name: supervised-session
description: Run a goal as a supervised workflow of workers with a task board.
---

### Opt in

Only when the user asks for one, run `dotfiles-session start --check '<check>' '<goal>'`. The goal is the user's words
plus what this conversation settled; the check is the project's own test or lint command, left out when there is none.
Do not read code first: the workflow does, and asks through its card.

### Drive

Pass on a change with `dotfiles-session steer`, a card answer with `answer`, a halt with `stop`, in the user's words.
Answer a card yourself when the user already decided it. Keep `dotfiles-session wait` in the background and act when it
returns. A hook shows the card after each reply, so never repeat it. When unsure, `dotfiles-session inspect`: QUIET is
normal, SILENT or STALLED means steer or stop.

When it finishes, verify the diff and the check yourself, repair what is wrong and deliver under the project's rules.
