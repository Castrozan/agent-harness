# context-pictures

Every `claude` session sends its older context as pictures through a shared local service, because they cost fewer
tokens. Hashes, ids and numbers can be misread, 1 in 43 at the Opus 5.6 size, so a new model needs a reading test on
real ones before it gets a profile in `default.nix`.
