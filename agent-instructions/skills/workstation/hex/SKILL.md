---
name: hex
description: Read Hex dictation history and meeting transcripts, transcribe audio files, and drive Hex dictation, vocabulary, speech models, settings, Labs and Annotate screen captures.
---

### Guide

Read `~/.local/share/hex-agent-guide/SKILL.md` for dictation, history, meetings, vocabulary and the app. Read
`~/.local/share/hex-annotate-guide/SKILL.md` when a message names or attaches a `.hexannotation` capture. The dotfiles
install both from the pinned Hex release. Where the installed command differs, trust `hex --help`.

### Editions

`kira` can dictate with Blood Hex, the 4.0 beta, or classic Hex 3.9.1. `hex-edition status` tells which one runs, and
`hex-edition blood` or `hex-edition classic` switches. Every other machine runs classic.

Blood Hex keeps its own history in `~/.blood-hex`, so `hex history` misses what was dictated in it: read those with
`"/Applications/Blood Hex.app/Contents/MacOS/blood-hex" --history QUERY`. It has none of the `hex` subcommands. Start and
stop dictation through `hex-dictation`, which drives whichever edition runs.

### Working with Lucas

When he points at something he said, showed or discussed, look it up before asking him to repeat it: `hex history` for
dictations, `hex annotate list` for screen captures, `hex meetings search` for calls. When dictation mishears a term,
offer to add it to the vocabulary.

### Configuration

`machine-configuration/voice/` in the dotfiles owns Hex. `hex-settings.json` applies to every machine,
`hex-darwin-settings.json` to macOS, and `hex-vocabulary.json` holds each term with its misheard spellings. Change them
there and rebuild, because `hex settings set` and `hex labs on` create drift. Removing a term from the file leaves it in
Hex, so also run `hex vocabulary remove`.

Blood Hex takes `blood-hex-settings.json` and the same vocabulary file each time `hex-edition blood` runs, without a
rebuild.

Holding the voice key in an interactive Claude Code prompt records through Hex. The mod at
`agent-harness/harnesses/claude-code/plugins/mods/hex-dictation` owns that, with the built-in voice mode turned off.
Releasing the key sends the text when the box held nothing else; a draft typed first waits for Enter.

### Privacy

History, captures and meetings hold private speech and other people's voices. Read only what the task needs, and keep
their content out of commits, public repositories and outside services. Start a recording, or clear or delete any of
them, only when he asks.
