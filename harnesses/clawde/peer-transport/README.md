# Peer messages

`a2a notify` types into a session once its turn has ended, whatever still runs in its background. `a2a send` and `ask`
type into a running turn, and cancelling one cancels every task in that turn. A sender inside a session gets one message
from `a2a` when its own still waits after five minutes, with the reason.

- Claude Code writes its turn state to `~/.claude/sessions/PID.json`: `busy`, or `idle` and `shell` once the turn is
  over. Rex says `working` while any background command runs, so its word alone never means a running turn.
- Waiting messages are files in `~/.local/state/a2a/mail` until they are delivered. They outlive the daemon and follow
  their session to a new pane. Never delete one to unblock a session.
- A delivery cut short is `uncertain`. After 20 seconds the recipient's transcript settles it: delivered, or typed again.
  Other harnesses have no such proof: check the recipient, then `a2a ack PANE_ID MESSAGE_ID`.

Agents without a pane are declared in `clawde.a2a.remotePeers.<name>`. Their task carries a ready `curl` reply: the
first reply ends the task, and none within `replyTimeoutSeconds` fails it. A Grok bot cannot reach loopback, so it
replies through the desktop app on the machine whose label equals its hostname.
