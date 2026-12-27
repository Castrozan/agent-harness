# claudex

`claudex` runs Claude Code on a ChatGPT subscription through a local CLIProxyAPI at `127.0.0.1:8317`, on the hosts in
`hostsWithClaudex`. Requests return 502 until `claudex-login` completes OAuth in a browser; later logins need no rebuild.
Credentials are in `~/.cli-proxy-api/`, logs in `~/.local/state/cli-proxy-api/cli-proxy-api.log`.

`gptModelFor*Tier` choose model and effort. Every background Claude Code call spends the subscription, so lower the haiku
tier when that matters. The launcher forces `--model`, because the shared `settings.json` would otherwise bypass that
mapping. Do not point this at an Anthropic subscription: Anthropic bans that reuse.
