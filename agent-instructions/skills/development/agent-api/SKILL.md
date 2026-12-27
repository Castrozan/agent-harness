---
name: agent-api
description: Make videos; scrape, transcribe, run compute jobs.
---

### Capabilities

`agent-api` fronts private providers: list its capabilities and read a schema before running one. A configured account
is not permission to spend.

For any video run `film.guide` first, even when the request names a tool: pick `story` for places and characters or
`motion` for type and interfaces, then follow its guide with `media-film`. Use `media-generation` only for photographic
footage or another voice.

### Compute jobs

A job receives nothing from this session, neither files nor environment. Size its memory, CPU and time, because the
defaults fit one small core, and cancel it once read: a finished job holds its unit.
