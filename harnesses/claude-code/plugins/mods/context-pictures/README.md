# context-pictures

Every `claude` session sends its older context as pictures through a shared local service, because they cost fewer
tokens. Hashes, ids and numbers can be misread, 1 in 43 at the Opus 5.6 size, so a new model needs a reading test on
real ones before it gets a profile in `default.nix`.

Claude Code sends a summary request with the whole conversation again, and redrawing it lost the prompt cache. The
plugin turns it into a short continuation of the conversation the API already stores, with low effort, and sends the
whole request only when the API refuses that.
