---
name: explore
description: Search current code across text, callers and context in three cycles. Use for repo sweeps, not Git history.
---

### Three cycles

Cycle one casts wide and reads nothing: fire several independently worded searches at once and collect paths only. Cycle
two reads the survivors and follows their edges: imports, callers, and the names those files reveal. Cycle three closes
the gaps: search for what the first two implied but never confirmed, the caller nobody found, the test that should
exist, the config that wires it. Stop early when a cycle surfaces nothing new, and never run a fourth.

### Word the query several ways

In cycle one search the identifier, the human synonym, the error or log string it would emit, the config key that would
enable it, and the path shape it would live under. A concept absent under every one of those is genuinely absent.

### History belongs to coding

Questions about when, why, evolution, past states or deleted code are Git archaeology: load the coding skill and its
history guidance instead.

### Return the conclusion

Answer the question asked, with `file_path:line_number` citations. Never paste file bodies, search dumps or the log of
what you tried. State plainly what you could not find and which searches you ran to conclude it is absent, because an
unfound thing and an unsearched thing are not the same answer.

### Cheap model

Run explore on a cheap model, since it reads widely and judges little. On OpenCode that means a free flash tier such as
`opencode/deepseek-*-flash-free`; the pattern only illustrates the tier and is not a valid model id, so pick a concrete
id from the provider's current list.
