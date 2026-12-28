---
name: blood
description: Write, test and review Blood code.
---

### Source of truth

Blood breaks its syntax between releases, so what you remember of it is wrong. Learn it from the project's own compiler
through `blood guide`, before writing and again whenever a diagnostic surprises you. Skip the upstream repository's
skill, a manual that repeats the guide and can describe another release.

### Limits

Use the compiler the project pins. The upstream installer and `blood update` put a second one beside it that drifts.
Look for a first-party package before writing your own. Upstream's cryptography and TLS packages are unaudited, so keep
them out of anything exposed.
