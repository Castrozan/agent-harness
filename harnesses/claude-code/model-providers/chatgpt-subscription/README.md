# claudex

`claudex` runs Claude Code on a ChatGPT subscription through a local CLIProxyAPI. Requests return 502 until
`claudex-login` completes. The launcher forces `--model`, because the shared `settings.json` would bypass the
`gptModelForTier` mapping. Never point it at an Anthropic subscription: Anthropic bans that reuse.
