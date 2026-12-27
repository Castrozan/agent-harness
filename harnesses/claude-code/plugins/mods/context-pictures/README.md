# context-pictures

Every `claude` session sends its older context as pictures through a shared local service, because they cost fewer
tokens. The original text goes out when the model has no page profile in `default.nix`, or the service is missing or
slow. Hashes, ids and numbers can be misread, 1 in 43 at the Opus 5.6 size. A new model needs a reading test on real
paths, numbers and hashes before it gets a profile.
