---
name: background-waits
description: Track background Bash and Monitor waits that stayed silent, and fix the wait guard when it denies a sound wait or lets a bad one by.
---

### Guard

The PreToolUse wait guard denies any wait paced by a sleep (a sleeping loop or a fixed delay) in foreground Bash,
backgrounded Bash and Monitor, and names the event that should end it. It also denies `orchestrator watch` in
backgrounded Bash, which notifies only when the command exits; run it under Monitor. Its logic is `hooks/runtime/pre-
tool-use/common/background_wait_shape_classifier.py`, and the event suggestions live in
`wait_target_event_replacements.py` beside it. Work in this repository follows its commit, review and rebuild rules.

### Event waits

`wait-for-event` blocks until a file gains a matching line or processes exit, woken by kernel events; `--help` owns
the flags. When a denial names the `unknown` target for a wait that has an event source, add that target and its
replacement to `wait_target_event_replacements.py` rather than making an exception.

### Tracking

Run `background-wait-tracker scan`, then `background-wait-tracker list`; `--help` owns the flags. No hook fires when a
background task ends or a session sits waiting, so the tracker reads Claude Code transcripts, the only record holding
the launch, task id and completion notification together.

A command is recorded only with proof of silence: a first notification that came late, a `TaskStop` by the agent, or a
harness report of a task still running. A wait whose session simply ended leaves no proof, so an empty listing does
not show that every wait fired.

### Deciding each record

`list` shows records that never notified, that the guard still allows and that nobody dismissed. `show` each one and
read its launch in the transcript. If the shape cannot notice that what it waits on is gone, tighten the classifier so
it denies. If the wait was sound and merely slow, `dismiss` it with the reason. A record that already reads `denied`
needs nothing.

### Traps

The classifier sees only command text, so a wait hidden inside a script file reads as `not-a-wait`; fix the shape of
the script's loop, not its path. A rule widened to catch one silent wait can deny ordinary polls with it, so test the
classifier on a normal poll after every change. Transcripts carry peer names, pane ids, hosts and paths from private
work, and this repository is public: write neutral values in anything you commit.
