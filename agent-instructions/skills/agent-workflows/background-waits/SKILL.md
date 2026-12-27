---
name: background-waits
description: Fix the wait guard when it blocks a sound wait or passes a silent one.
---

### Guard

The hook that denies sleeping waits judges in `hooks/runtime/pre-tool-use/common/background_wait_shape_classifier.py`. A
denial naming target `unknown` means a missing entry in `wait_target_event_replacements.py` beside it, not an exception.

### Silent waits

`background-wait-tracker scan`, then `list`, finds background commands that never reported and that the guard allows.
`show` each: tighten the classifier when the shape cannot notice that its target is gone, otherwise `dismiss` it. Commit
neutral values only: transcripts are private and this repository is public.
