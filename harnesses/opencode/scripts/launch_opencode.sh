#!/usr/bin/env bash

unset OPENCODE_REX_AUTORESTORE
case "$#:${1:-}" in
1:--help | 1:-h | 1:--version | 1:-v) exec "$OPENCODE_LAUNCHER_AUTHENTICATED" "$@" ;;
esac

case "${1:-}" in
acp | api | auth | completion | debug | mcp | models | plugin | reload | serve | service | session | stats | uninstall | update | upgrade | pair | run)
	;;
*)
	"$OPENCODE_LAUNCHER_INSTRUCTIONS_REFRESH" || true
	export OPENCODE_CONFIG="$OPENCODE_LAUNCHER_CONFIG_OVERLAY"
	export AGENT_INTERACTIVE_PREFERENCES_PATH="$OPENCODE_LAUNCHER_INSTRUCTIONS_FILE"
	export OPENCODE_REX_AUTORESTORE=1
	export OPENCODE_REX_RESUME_CREDENTIAL="${OSC7577_TOKEN:-}"
	for argument in "$@"; do
		case "$argument" in
		--) break ;;
		--standalone | --server | --server=*) unset OPENCODE_REX_AUTORESTORE ;;
		esac
	done
	;;
esac
exec "$OPENCODE_LAUNCHER_AUTHENTICATED" "$@"
