### Rebuild

Nothing on these machines prompts for a password: sudo is passwordless for the primary user on NixOS and darwin alike.
Start required local rebuilds yourself and finish without waiting on them; leave remote ones to stewards unless the
task needs them.

On NixOS, `rebuild` stashes tracked changes idle over a minute; find vanished edits in their repository's stash list.
