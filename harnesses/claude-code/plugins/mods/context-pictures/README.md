# context-pictures: old context as pictures inside `claude`

Every `claude` session sends its older context to Anthropic as picture pages, which cost fewer input tokens than the
same text. There is nothing to start or choose. Each model has its own page profile, because models differ in the
smallest letters they read reliably: Opus 5.6 gets small letters, Opus 5.5, Fable 5.2 and Sonnet 5.5 get larger ones.

The mod hands each request body to one local picture service, which renders it with
[pxpipe](https://github.com/teamchong/pxpipe), and Claude Code then sends the result to Anthropic itself. No custom API
address is set, because Claude Code refuses Remote Control behind one.

## When the original text is sent

- The model has no page profile in `default.nix`, or pxpipe expects no saving.
- The picture service is missing, crashed or slower than ten seconds. The next request finds a new one.
- Anthropic rejects the pictured request with status 400 or 413.

The first session starts the service, all sessions share it, and it exits after ten idle minutes.

## Limits

- **Exact values:** hashes, IDs and numbers can be misread, 1 of 43 at the Opus 5.6 page size. Look such a value up
  again before acting on it.
- **New models:** a model needs a reading test on real paths, numbers and hashes before it gets a page profile.

`/tmp/context-pictures-<uid>/requests.jsonl` records the size and picture count of each request, never its content.
