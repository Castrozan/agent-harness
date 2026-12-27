# claudex

`claudex` runs Claude Code on a ChatGPT subscription through a local CLIProxyAPI, on the hosts in `hostsWithClaudex`.
Requests return 502 until `claudex-login` completes. `gptModelFor*Tier` choose model and effort; every background call
spends the subscription. The launcher forces `--model`, because the shared `settings.json` would otherwise bypass that
mapping. Never point it at an Anthropic subscription: Anthropic bans that reuse.
