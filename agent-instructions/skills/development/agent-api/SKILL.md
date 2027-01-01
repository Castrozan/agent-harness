---
name: agent-api
description: Launch sub-agents or a swarm on any model or harness; get voices, images, films, transcripts, downloads, web pages and compute jobs.
---

### Capabilities

`agent-api --help` lists what it can get, each with a call to copy. A configured account is not permission to spend.

For work bigger than one file, such as a full film, run `toolbox.guide` first: it names the workspace and where to start
in it.

### Agents on other models

When Lucas names a model or harness your own subagent tool lacks, or asks for a swarm of one, launch it with `agent-api
run agent.run` or, for several tasks, `agent-api run agent.swarm`, in the background so its end notifies you. Pass the
model he named and leave out `--harness` unless he named one; `agent.models` lists names and the efforts each takes.
Read early answers and progress with `agent-api operation ID`. Write each task whole, because the agent knows nothing of
your conversation. An answer that needed a tool and shows `tool_calls` 0 was made up: ask again with `agent.run
--session`, plus `--host chise` when a swarm ran it. When OpenCode Go reports its weekly limit, switch the account where
the swarm runs, `opencode auth switch opencode "second account"`: Go calls follow that entry, not `opencode-go`.

### Media

For any video run `film.guide` first, even when the request names a tool: pick `story` for places and characters,
`motion` for type and interfaces or `camcorder` for a scene that looks filmed, then follow its guide with `media-film`.

`media-image`, `media-speech`, `media-movie` and `media-video` hold the options the quick jobs leave out. After a failure
inspect the operation and its children before choosing a new UUID, because a new parent can charge again for assets
already made. Watch the result against the script: assembly checks nothing creative.

### Compute jobs

A job receives no files or environment. Size its memory, CPU and time, because the defaults fit one small core, and
cancel it once read: a finished job holds its unit.
