#!/usr/bin/env bash

unset OPENCODE_REX_AUTORESTORE
case "$#:${1:-}" in
1:--help | 1:-h | 1:--version | 1:-v) exec @opencodeAuthenticated@/bin/opencode "$@" ;;
esac

case "${1:-}" in
acp | api | auth | completion | debug | mcp | models | plugin | reload | serve | service | session | stats | uninstall | update | upgrade | pair | run)
	;;
*)
	export OPENCODE_CONFIG="@interactiveSessionConfigOverlay@"
	export AGENT_INTERACTIVE_PREFERENCES_PATH="@interactivePreferencesFile@"
	export OPENCODE_REX_AUTORESTORE=1
	for argument in "$@"; do
		case "$argument" in
		--) break ;;
		--standalone | --server | --server=*) unset OPENCODE_REX_AUTORESTORE ;;
		esac
	done
	;;
esac
exec @opencodeAuthenticated@/bin/opencode "$@"
