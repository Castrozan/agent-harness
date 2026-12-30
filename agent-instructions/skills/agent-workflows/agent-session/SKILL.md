---
name: agent-session
description: Launch a session, hand off work, or run sub-agents or a swarm on another model or harness, such as DeepSeek or Codex, with the shell command `agent-api run agent.swarm --help`. Restart, compact or end a session, or change your own effort. When Lucas sends you off in any words (get out, see ya, that's all), never just say goodbye, run `agent-session exit`.
---

### Launching

For sub-agents or a swarm on another model or harness, whose answers return to you, run `agent-api run agent.run --help`
or `agent-api run agent.swarm --help`. The rest of this section is for a session of its own.

Launch a session Lucas asks for, or hand work to one, through `agent-session`, with a brief that holds his words and
every path. Settle the brief first, because the session is then his: never watch it, message it, direct it or have it
report back, except to pass on words he gives you for it. Staying with it is orchestrating, only when he asks.

For your own work use a session only for another harness or machine, or a context it already holds; otherwise a
subagent. Give each that edits code its own worktree, judge its artifact and not its report, and close only what you
opened.

### Changing effort

When Lucas asks you to change your own effort, run `agent-session effort LEVEL` last: Claude Code, Codex and Pi restart
into the same conversation, and OpenCode switches in place. Take the level you report from `agent-session effort`. Never
type `/effort` in Claude Code, since it also changes the default of every new session.

### Ending

When Lucas dismisses you, in any words, say a short goodbye, then run `agent-session exit` last, since it can close the
pane at once. A goodbye alone leaves the session open, and `EndConversation` is not for this. Asking whether you are
done, or dismissing something else, is not a dismissal.

`agent-session` acts on your own pane once your turn ends, so save what you need first. Restart and compact resume you
with a prompt, even when compaction failed. Clawde-managed sessions refuse; never force them with signals.
