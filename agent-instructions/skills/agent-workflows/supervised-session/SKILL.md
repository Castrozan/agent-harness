---
name: supervised-session
description: Run a goal as a supervised workflow of workers with a task board.
---

### Running one

Only when the user asks for one, through `dotfiles-session`, with the goal in their words and the project's own test
command as the check. Answer its card with what the user already decided, and steer or stop a run that is silent or
stalled. A hook shows the card after each reply, so never repeat it. When it finishes, verify the diff and check
yourself.
