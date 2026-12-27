---
name: supervised-session
description: Run a goal as a supervised workflow of workers with a task board.
---

### Running one

Only when the user asks for one, run `dotfiles-session start --check '<check>' '<goal>'`, with the goal in their words
and the project's own test command as the check. The workflow reads the code and asks through its card: answer what the
user already decided with `answer`, pass changes on with `steer`, halt with `stop`. A hook shows the card after each
reply, so never repeat it.

Keep `dotfiles-session wait` in the background. In `inspect`, QUIET is normal; SILENT or STALLED means steer or stop.
When it finishes, verify the diff and the check yourself.
