# Peer messages

`a2a notify` queues a message until its target is idle. `a2a send` and `ask` type into a busy target, one delivery at a
time, and cancelling one cancels every task in that turn. Unsent text in the composer or a blocked target refuses with 502
before any input.

A timeout or lost acknowledgment leaves a notification `uncertain`: it may have been delivered, so it is never resent by
itself. Check the recipient, then `a2a ack PANE_ID MESSAGE_ID`, and send a new one only when it never arrived. Mailboxes
live in the daemon: a restart loses them and proves nothing, so never restart it to clear them.

## Webhook peers

Agents without a pane, such as the Grok bot, are declared in `clawde.a2a.remotePeers.<name>`, with `urlFile` and
`secretFile` from agenix, never the store. Those files are read at each delivery, and only https URLs or loopback are
accepted. The task carries a ready `curl` reply for the daemon's host: a 2xx answer means accepted, the first reply ends
the task, and none within `replyTimeoutSeconds` fails it. A Grok bot cannot reach loopback, so it replies through the
desktop app's local tools on the machine whose label equals its hostname.
