# claude-go

Console Go's Anthropic Messages endpoint loses the tool name, so Claude Code's first message fails with
`missing field name` or another error per model. The OpenAI form works, so `claude-go` translates through a local proxy.
Delete this module once that endpoint accepts a request with tools.
