### Rebuild

Rebuild is sudoless: a NOPASSWD sudoers rule covers it (blanket on NixOS, command-scoped to the nix commands on darwin),
so the `rebuild` command never prompts for a password. A bare `sudo -n true` probe can still fail on darwin because the
rule is command-scoped, not blanket - do not conclude from that probe that the rebuild needs a password. When a rebuild
is required, run it yourself, wait for it to finish, and report the result; never defer it to the user or hand back a
command for the user to type.

On NixOS, `rebuild` stashes tracked changes left idle for over a minute in this checkout and its submodules, because the
build refuses a dirty source. Edits that vanish from the tree after a peer's rebuild sit in that repository's stash
list, labelled as set aside by the rebuild; apply them from there instead of rewriting them.
