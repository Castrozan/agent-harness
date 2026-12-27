---
name: hex
description: Read Hex dictations, meetings, captures; transcribe; edit vocabulary.
---

### Using it

When Lucas points at something he said, showed or discussed, look before asking: `hex history` for dictations,
`hex annotate list` for captures, `hex meetings search` for calls. `~/.local/share/hex-agent-guide/SKILL.md` and
`~/.local/share/hex-annotate-guide/SKILL.md` are the manuals. On kira `hex-edition status` says which edition runs, and
Blood Hex keeps its own history, read with `"/Applications/Blood Hex.app/Contents/MacOS/blood-hex" --history QUERY`.

When dictation mishears a term, offer to add it to `hex-vocabulary.json` in `machine-configuration/voice/`, which owns
all Hex settings; `hex settings set` only creates drift. Removing a term also needs `hex vocabulary remove`. These hold
other people's voices: keep them out of commits and outside services, and record or delete only when he asks.
