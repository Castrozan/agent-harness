---
name: hex
description: Read Hex dictation history and meeting transcripts, transcribe audio, drive Hex dictation and vocabulary, annotate captures.
---

### Guides

Read `~/.local/share/hex-agent-guide/SKILL.md` for dictation, history, meetings, vocabulary and the app, and
`~/.local/share/hex-annotate-guide/SKILL.md` when a message names or attaches a `.hexannotation` capture. Where the
installed command differs, trust `hex --help`.

### Editions

`kira` can dictate with Blood Hex (4.0 beta) or classic Hex 3.9.1: `hex-edition status` shows which runs and
`hex-edition blood|classic` switches; every other machine runs classic. Blood Hex keeps its history in `~/.blood-hex`,
so `hex history` misses it: use `"/Applications/Blood Hex.app/Contents/MacOS/blood-hex" --history QUERY`, which has none
of the `hex` subcommands. Start and stop dictation through `hex-dictation`, which drives whichever edition runs.

### Working with Lucas

When he points at something he said, showed or discussed, look it up before asking him to repeat it: `hex history` for
dictations, `hex annotate list` for screen captures, `hex meetings search` for calls. When dictation mishears a term,
offer to add it to the vocabulary.

`machine-configuration/voice/` owns Hex configuration: `hex-settings.json` (all machines), `hex-darwin-settings.json`
(macOS) and `hex-vocabulary.json` (each term with misheard spellings). Change them there and rebuild, since `hex
settings set` and `hex labs on` create drift. Removing a vocabulary term from the file leaves it in Hex, so also run
`hex vocabulary remove`. Blood Hex takes `blood-hex-settings.json` and the vocabulary file on each `hex-edition blood`.

Holding the voice key in an interactive Claude Code prompt records through Hex, owned by the mod at
`agent-harness/harnesses/claude-code/plugins/mods/hex-dictation` with built-in voice mode off. Releasing sends the text
when the box held nothing else; a draft typed first waits for Enter.

### Privacy

History, captures and meetings hold private speech and other people's voices. Read only what the task needs, keep their
content out of commits, public repositories and outside services, and start a recording or clear or delete any of them
only when he asks.
