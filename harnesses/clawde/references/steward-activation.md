### Closure identity

Audit an activation by store path: compare `/run/current-system` before and after against the closure the validating
build produced. Never compare with `/nix/var/nix/profiles/system`: the profile holds the deploy-rs activatable wrapper
around that closure, so the two paths differ on a healthy machine. A failed switch rolls the profile back.

Every host whose build resolves the stewarded repo through a `git+file` reference (a wrapper flake taking the checkout as
an input, or the checkout itself on the darwin backend) answers the toplevel for whatever the checkout holds right now.
The one-command check exists only while the checkout sits on the revision in question and returns a different closure
once you sync. On the direct form a lockless `git+file` reads tracked working-tree content rather than HEAD, so an
uncommitted edit moves the answer too. Capture the live closure's identity before moving the checkout, never after;
otherwise attributing a generation somebody else activated needs an explicit input override.

### The local green proof is the only gate on main

Required status checks are configured on `main`, but the fleet's pushes bypass them: the remote answers each push with
the rule violation reported as bypassed. Branch protection never blocks a steward, so the green-before-push proof each
machine runs is the only protection the branch has.

Read the ruleset with `gh api repos/<owner>/<repo>/rules/branches/main`, not from a push message, which reports every
required check as expected while none has reported yet. Required contexts name jobs while a run watcher reports
workflows: watching the workflow that contains those jobs is a superset of the ruleset, never the reverse.

A workflow triggered on `pull_request` alone runs on no direct push, and stewards never open one, so every commit is
published without it. A run watcher that catches every run a push produced is complete for that push and still short of
the repository's full workflow set; enumerate the workflow directory to see the difference.
