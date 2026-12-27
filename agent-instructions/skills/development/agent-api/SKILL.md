---
name: agent-api
description: Make videos and animated explainers; scrape, transcribe, compute jobs.
---

### Capabilities

`agent-api` fronts private providers: list its capabilities, read the chosen one's schema, then run it. A configured
account does not mean free quota or permission to spend.

For any video run `film.guide` first, even when the request names a tool: pick `story` for places and characters or
`motion` for type and diagrams, and follow the guide it returns with `media-film`. Use `media-generation` only for
photographic footage or another voice.

### Compute jobs

Submit a command only when compute placement names another host and it would run over a minute or strain this machine.
The job receives nothing from this session, neither files nor environment, so everything it needs must be reachable from
that host. Size memory, CPU and time in the request, because the defaults fit one small core. Cancel it once read: a
finished job holds its unit.
