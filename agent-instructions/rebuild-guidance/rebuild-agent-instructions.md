### Rebuild

Rebuild never prompts for a password; on darwin its sudo rule is command-scoped, so a failing `sudo -n true` proves
nothing. Run a required rebuild yourself, wait for it to finish and report the result; never hand it to the user.

On NixOS, `rebuild` stashes tracked changes idle over a minute; find vanished edits in their repository's stash list.
