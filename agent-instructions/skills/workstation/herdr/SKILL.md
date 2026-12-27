---
name: herdr
description: Run herdr workspaces, tabs, panes and agents on chise. Macs use rex.
---

### Working

Only chise runs herdr; its Macs run Rex. `herdr <noun> --help` lists the verbs. Unrelated work goes in a new tab:
`herdr tab create --workspace "$HERDR_WORKSPACE_ID" --cwd <dir> --no-focus`, then
`herdr pane run <root pane id> <command>`. To hand work to another agent load `orchestrate`. `pane run` presses Enter
and suits shell lines; prose goes through `herdr agent prompt`. Wait with `herdr agent wait <target> --until idle`
before the first prompt, since text sent before the first frame sits unsubmitted, and never poll.

Headless `claude --print` is refused; a sanctioned one-off takes the prefix `CLAUDE_HEADLESS_SANCTIONED=1`.

### Closing

Close every pane and tab you made, never one you did not, unless the user took it over. Closing is final and takes every
agent inside, so list again right before it and pass a literal id.

### Traps

Creating without `--no-focus`, or focusing, moves the human's view. On a US layout the prefix plus a shifted digit is
literally the close-tab or split character, so never type chords blind. Ids change when a server restarts. After a
rebuild the old server keeps running and rejects newer commands: compare versions before calling one unsupported. Never
rename a pane: herdr reads agent state from its title.
