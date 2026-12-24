# claude-pxpipe: Claude Code with old context as pictures

Starts Claude Code through a private [pxpipe](https://github.com/teamchong/pxpipe) proxy that renders older context as
picture pages, which cost fewer input tokens than the same text. It is opt-in: plain `claude` never touches it, and the
proxy starts and stops with the launch.

```
claude-pxpipe
```

Arguments pass through to Claude Code, and `--model claude-opus-5-6` is the default.

## When to use it

Use it for long sessions that read a lot. In one paired trial it cost 25% less over a whole session. On five short
coding tasks, two runs with it cost the same on average as one run without it.

## Limits

- **Model:** only Opus 5.6 requests are rendered; other models pass through unchanged. In reading tests, Fable 5.2 and
  Opus 5.5 misread the pages too often.
- **Exact values:** hashes, IDs and numbers can be misread, 1 of 43 at the page size set here. Look such a value up
  again before acting on it.
- **Resumed sessions:** the provider can reject the first request with status 400. Claude Code then retries without its
  mid-conversation tool changes and continues.

Each launch logs below `~/.local/state/claude-pxpipe`.
