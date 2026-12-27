---
name: herdr
description: Panes, tabs and agents on chise.
---

### Working

Only chise runs herdr; the Macs run Rex. Unrelated work goes in a new tab:
`herdr tab create --workspace "$HERDR_WORKSPACE_ID" --cwd <dir> --no-focus`, then
`herdr pane run <root pane id> <command>`. To hand work to another agent load `orchestrate`. `pane run` presses Enter
and suits shell lines; prose goes through `herdr agent prompt`. Wait with `herdr agent wait <target> --until idle`
before the first prompt, since text sent before the first frame sits unsubmitted.

Headless `claude --print` is refused; a sanctioned one-off takes the prefix `CLAUDE_HEADLESS_SANCTIONED=1`.

### Traps

Closing a pane or tab is final and takes every agent inside: list again right before it, pass a literal id, and close
only what you made. Anything without `--no-focus` moves the human's view. On a US layout the prefix plus a shifted digit
is the close-tab or split character, so never type chords blind. After a rebuild the old server keeps running and
rejects newer commands. Never rename a pane: herdr reads agent state from its title.
