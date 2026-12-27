---
name: media-generation
description: Generate images, speech, narration and movies through the personal media API. Use for media-image, media-speech, media-movie, media-video.
---

### Interface

Use `media-image`, `media-speech`, `media-movie` and `media-video` as the consumer boundary: read their help and
discovery output for supported controls, and `media-movie schema` for scene inputs. Keep provider SDKs and credentials
inside adapters. Films made from code belong to agent-api. `media-movie` assembles explicit scenes into an MP4; the
directing pipeline owns scripts, editorial judgment and quality acceptance. Pick the native video API for trusted
compiled compositions.

### Traps

Inspect failed or interrupted operations and their child receipts before choosing another UUID: a new parent operation
can charge again for assets the failed one already generated. Account usage snapshots are observations, not
reservations. Movie assembly does not establish creative quality or check that narration expresses the requested
feeling, so inspect the finished artifact against the script. Available timestamps do not imply captions are burned in;
discovery states whether captions and music are assembled.

Provider API credentials have their own billing; an interactive image tool in an agent session does not provide a
headless API credential. Keep unknown dollar charges unknown until reconciled with provider evidence.
