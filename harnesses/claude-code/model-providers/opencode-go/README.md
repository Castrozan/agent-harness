# claude-go

Console Go's Anthropic Messages endpoint loses the tool name, so Claude Code's first message fails with
`missing field name`, or a different error for each upstream model. The same request in OpenAI form works, so `claude-go`
translates through a local proxy. Its models come from `harnesses/opencode/go-provider.nix`, and its configuration is
rendered at start because it holds the API key. Delete this module once that endpoint accepts a request with tools.
