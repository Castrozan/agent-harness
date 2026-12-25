---
name: agent-api
description: Make videos, promos, short films and animated explainers from code, or use private APIs for scraping, downloads, transcription, documents and media generation, run jobs on other compute hosts, and read or set directives. Use for any request to make a video.
---

### Consumer boundary

Use `agent-api` for private provider capabilities. Choose from its live discovery and inspect the selected input schema;
keep provider credentials and SDKs inside adapters. A configured account does not establish free quota or an authorized
generation budget.

### Films

For any video, run the `film.guide` capability first, even when the request names a tool. Without input it lists the
styles; choose the one the film needs, `story` for places, characters and 3D scenes and `motion` for type, shapes and
diagrams, then run it again with that `style` and follow the returned guide with the `media-film` command.

Use [media-generation](../../media/media-generation/SKILL.md) instead only for photographic footage or another voice.

### Directives

A directive is the user's standing order with a fixed set of targets, such as the host that runs compute jobs. List
directives through the gateway before heavy work they govern, and change one only when the user asks.

### Compute jobs

When compute placement names another host, submit a command as a compute job only when it should run over a minute or
would strain this machine, and its inputs are reachable from that host; otherwise run it here. Size its memory, CPU and
runtime limits in the request, because the defaults fit a small single-core job. A job receives none of the session's
environment or files, so it brings its tools itself. Follow it through status and logs,
then cancel it, because a finished job holds its unit until cancelled.

### Browser context

Use the [browser skill](../../workstation/browser/SKILL.md) when the task depends on an authenticated browser session.
