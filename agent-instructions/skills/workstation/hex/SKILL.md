---
name: hex
description: Read Hex dictation history and meeting transcripts, transcribe audio files, and drive Hex dictation, vocabulary, speech models, settings, Labs and Annotate screen captures.
---

### Guide

Read `~/.local/share/hex-agent-guide/SKILL.md` and follow it. The dotfiles install it from the pinned Hex release. Where
the installed command differs, trust `hex --help`.

### Configuration

`machine-configuration/voice/` in the dotfiles owns Hex's settings, model and Labs, with separate macOS and Linux
modules. Change them there and rebuild, because `hex settings set` and `hex labs on` create drift. Vocabulary is Hex's own data; edit it with `hex vocabulary`.

### Privacy

Lucas keeps dictation history off, so an empty `hex history` is expected. Turn it on, or record his microphone or
screen, only when he asks.
