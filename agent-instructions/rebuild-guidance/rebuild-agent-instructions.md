### Rebuild

Nothing on these machines prompts for a password: sudo is passwordless for the primary user on NixOS and darwin alike.
Run a required rebuild yourself, wait for it to finish and report the result; never hand it to the user.

On NixOS, `rebuild` stashes tracked changes idle over a minute; find vanished edits in their repository's stash list.
