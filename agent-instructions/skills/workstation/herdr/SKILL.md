---
name: herdr
description: Agents still in herdr on chise.
---

### Working

Every machine runs its sessions in Rex, chise through brex: use the `rex` skill for panes, tabs and new agents. herdr
stays on chise as the way back until Lucas drops it, so touch it only for a session `herdr agent list` still shows, and
start nothing new there. Prompt an agent only once it is idle, since earlier text sits unsent.

### Traps

Closing a pane or tab takes every agent inside: list again right before it, and close only what you made. Never type
chords blind. Never rename a pane: herdr reads agent state from its title. After a rebuild the old server keeps running
and rejects newer commands.
