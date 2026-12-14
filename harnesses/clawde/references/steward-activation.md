### Closure identity

Audit an activation by store path, comparing `/run/current-system` before and after against the closure the validating
build produced. Never compare it with `/nix/var/nix/profiles/system`: the profile holds the deploy-rs activatable wrapper
around that closure, so the two store paths differ on a healthy machine. A failed switch rolls the profile back.

That audit carries an ordering constraint worth holding, because losing it costs the evidence rather than the machine.
Every host whose build resolves the stewarded repo through a `git+file` reference has it. That reference is either a
wrapper flake taking the checkout as an input, or the checkout itself, which is the darwin backend's form. Resolving the
flake's toplevel answers for whatever the checkout holds right now. The one-command check therefore exists only while
the checkout sits on the revision in question. It returns a different closure the moment you sync.

On the direct form it is sharper still, since a lockless `git+file` reads tracked working-tree content rather than HEAD,
so an uncommitted edit moves the answer without any sync at all. Capture the live closure's identity before moving the
checkout, never after, or attributing a generation somebody else activated needs an explicit input override to
reproduce.

### The local green proof is the only gate on main

Required status checks are configured on `main`, and the fleet's pushes do not satisfy them, they bypass them. The
remote answers each push reporting the rule violation as bypassed. Branch protection therefore never blocks a steward,
and a push that skipped its local validation would land unchallenged. The green-before-push proof each machine runs is
therefore the only thing actually protecting the branch, load-bearing rather than a second belt behind the ruleset.

Read the ruleset with `gh api repos/<owner>/<repo>/rules/branches/main` instead of inferring it from a push message.
Expect its required contexts to name JOBS while a run watcher reports WORKFLOWS. A watch on the workflow containing
those jobs is a superset of the ruleset and implies it, never the reverse. A context whose name matches a workflow name
exactly is a coincidence of that job being named after its workflow, not a counterexample.

Reading the push message instead invites a second wrong conclusion, since it reports every required check as expected
while none has reported yet, which is timing rather than a mismatch between contexts and jobs. The bypass is not the
whole gap either, because part of the check set is never invoked at all. A workflow triggered on `pull_request` alone
runs on no direct push. A fleet whose stewards never open one therefore publishes every commit without it, and coverage
sits in exactly that state.

A run watcher that catches every run a push produced is therefore complete for that push and still short of the
repository's full workflow set. Enumerate the workflow directory to see the difference rather than inferring it from a
run list.
