---
name: background-waits
description: Fix the wait guard when it blocks a sound wait or passes a silent one.
---

### Guard

A hook denies waits paced by a sleep and names the event that should end them; `wait-for-event --help` waits on a file
line or a process exit. The judgment is `hooks/runtime/pre-tool-use/common/background_wait_shape_classifier.py`, the
suggestions `wait_target_event_replacements.py` beside it. A denial that names target `unknown` for a wait with an event
source means a missing entry there, not an exception.

### Silent waits

`background-wait-tracker scan`, then `list`, finds background commands that never reported and that the guard still
allows. An empty list does not prove every wait fired. `show` each and read its launch: tighten the classifier when the
shape cannot notice that its target is gone, otherwise `dismiss` it as slow.

A wait hidden in a script file is invisible to the classifier, so fix the script. After widening a rule, check that a
normal poll still passes. Transcripts hold private names and this repository is public: commit neutral values only.
