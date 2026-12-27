# context-pictures

Every `claude` session sends its older context as pictures, through a shared local service that pxpipe renders for, because
they cost fewer tokens. The original text goes out when the model has no page profile in `default.nix`, nothing is saved,
the service is missing or slower than ten seconds, or Anthropic rejects the pictures.

Hashes, ids and numbers can be misread, 1 in 43 at the Opus 5.6 size: look such a value up before acting on it. A new
model needs a reading test on real paths, numbers and hashes before it gets a profile. Sizes and picture counts are in
`/tmp/context-pictures-<uid>/requests.jsonl`.
