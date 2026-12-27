# Peer messages

`a2a notify` waits for an idle target; `a2a send` and `ask` type into a busy one, and cancelling one cancels every task
in that turn. An `uncertain` notification may have been delivered: check the recipient, then
`a2a ack PANE_ID MESSAGE_ID`. Mailboxes live in the daemon, so never restart it to clear them.

Agents without a pane are declared in `clawde.a2a.remotePeers.<name>`. Their task carries a ready `curl` reply: the
first reply ends the task, and none within `replyTimeoutSeconds` fails it. A Grok bot cannot reach loopback, so it
replies through the desktop app on the machine whose label equals its hostname.
