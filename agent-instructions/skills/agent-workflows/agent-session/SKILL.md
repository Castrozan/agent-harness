---
name: agent-session
description: Restart, compact or exit this session from inside it; apply config.
---

### Commands

Run `agent-session restart`, `compact` or `exit` in the foreground; each acts on the pane you are in and only once your
turn ends. Commit and save what you need first, because only the disk survives, then finish your reply and stop: restart
and compact resume you with a continuation prompt, even when compaction failed. Exit only when everything is done and
summarized, since that is the last thing the human reads.

Restart and exit refuse Clawde-managed sessions, whose wrapper owns them. Never work around that with signals.
