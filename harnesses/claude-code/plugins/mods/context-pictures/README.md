# context-pictures

Every `claude` session sends its older context as pictures through a shared local service, because they cost fewer
tokens. Hashes, ids and numbers can be misread, 1 in 43 at the Opus 5.6 size, so a new model needs a reading test on
real ones before it gets a profile in `default.nix`.

A summary, or a replay after the API lost the conversation, sends everything again. The service then repeats the exact
bytes it sent before, kept in `sent/` beside its log, because one redrawn picture loses the whole prompt cache. The
plugin also asks for summaries at low effort: in blind tests they kept as much as at high effort, without the thinking.

Claude Code refuses a hook request over 4,194,304 characters, so the plugin sends a longer conversation in parts. Unsplit,
it went out without pictures and missed the cache.
