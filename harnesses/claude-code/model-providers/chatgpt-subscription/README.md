# claudex: Claude Code on a ChatGPT subscription

Runs Claude Code against a ChatGPT/Codex subscription instead of Anthropic billing, by bridging the Anthropic Messages API
through a local [CLIProxyAPI](https://github.com/router-for-me/CLIProxyAPI) instance. It is scoped to the hosts in
`hostsWithClaudex` and packages the proxy for x86_64 Linux and Apple silicon macOS.

## What it provides

- `cli-proxy-api`: the pinned proxy binary for each supported platform.
- A managed service keeping the proxy on `127.0.0.1:8317`, reading a read-only nix-store `config.yaml` and booting from
  the embedded model catalog (`--local-model`, so boot is offline-deterministic). Its upstream requests go through a
  loopback CONNECT gateway that dials IPv4 only, avoiding blackholed temporary IPv6 routes without touching the machine's
  IPv6 configuration.
- `claudex`: launches Claude Code pointed at the proxy. It forces the main loop to `gpt-6.2-sol(max)[1m]` with `--model`
  (the shared `settings.json` carries whatever model the user last switched to, which would bypass the opus-alias remap)
  and maps the sonnet and haiku tiers to `gpt-6.2-sol` at medium and low effort for subagent and background traffic.
  Select `fable` for GPT-6.2 Astra. A `--model` you pass yourself wins.
- `claudex-login`: the one-time interactive OAuth step.

## One-time setup

The proxy boots with zero credentials and returns 502 until authenticated. Run `claudex-login`: it opens a browser OAuth
flow (callback on `127.0.0.1:1455`), writes the credential under `~/.cli-proxy-api/` and reloads the proxy. The proxy
hot-reloads that directory, so re-logins need no rebuild. Then run `claudex`.

Credentials are `~/.cli-proxy-api/codex-<email>-<plan>.json`, logs `~/.local/state/cli-proxy-api/cli-proxy-api.log`, and
on macOS the service is `launchctl print gui/$(id -u)/com.dotfiles.cli-proxy-api`.

## Tuning

Change the `gptModelFor*Tier` bindings to swap model or effort. The proxy is open on loopback (`api-keys: []`), so
`ANTHROPIC_AUTH_TOKEN` in the launcher is a placeholder it ignores. The haiku tier maps to `gpt-6.2-sol(low)` and every
background Claude Code call spends subscription usage, so lower it to a cheaper Codex slug if that matters.

Anthropic bans subscription-key reuse through gateways; this bridges a ChatGPT subscription, which OpenAI tolerates. Do
not point the same pattern at an Anthropic subscription.
