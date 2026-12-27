### Budget

Count minimum and maximum model calls from the control flow, retries and per-item calls included; parallel calls are not
cheaper. A routine workflow stays at two model calls unless Lucas accepted more: ten for `dotfiles-fix-loop`, capped by
`max_iterations`; for `supervised-session`, one plan call, then at most five workers and one replan per lap. Give one
reviewer every lens instead of one call per dimension. Never put a model call in a loop over findings, files or other
model output. Fan out only when he asks for breadth, with every count capped.

### Calls

Pin model and effort on each call; an unpinned one inherits the caller's session. The runner drops unknown options
silently, so confirm a cap in a transcript. Use code for collection, filtering and aggregation. Write a diff or tree to a
file once and pass its path, naming the single command that reads it and forbidding per-file inspection: rediscovery is
where the time goes, and tool output past about 30 KB is cut to a preview.

### Placement

Dotfiles workflows are Archon YAML under `agent-harness/workflows/definitions/` or the owning skill's `workflow/`,
registered with a `dotfiles-*` command in `agent-harness/workflows/workflows-home-manager.nix`.
