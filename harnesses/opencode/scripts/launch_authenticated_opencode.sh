#!/usr/bin/env bash

case "$#:${1:-}" in
1:--help | 1:-h | 1:--version | 1:-v) exec "$OPENCODE_LAUNCHER_BINARY" "$@" ;;
esac

opencodeApiKeyFile="$OPENCODE_LAUNCHER_API_KEY_FILE"
if [[ -r "$opencodeApiKeyFile" ]]; then
	OPENCODE_API_KEY="$(cat "$opencodeApiKeyFile")"
	export OPENCODE_API_KEY
fi

if [[ -x "${OPENCODE_LAUNCHER_SIGN_IN:-}" ]]; then
	"$OPENCODE_LAUNCHER_SIGN_IN" || true
fi

for argument in "$@"; do
	case "$argument" in
	--server | --server=* | --standalone)
		exec "$OPENCODE_LAUNCHER_BINARY" "$@"
		;;
	*) ;;
	esac
done

case "${1:-} ${2:-}" in
"mcp list" | "mcp auth" | "mcp logout" | "plugin list" | "plugin check" | "plugin update" | "debug agents" | "debug config")
	command="$1"
	subcommand="$2"
	shift 2
	set -- "$command" "$subcommand" --standalone "$@"
	;;
"run "* | "mini "* | "api "* | "auth "* | "machine "* | "models "* | "reload "* | "session "* | "stats "*)
	command="$1"
	shift
	set -- "$command" --standalone "$@"
	;;
"acp "* | "completion "* | "debug "* | "mcp "* | "plugin "* | "serve "* | "service "* | "uninstall "* | "update "* | "upgrade "* | "pair "* | "--help "* | "-h "* | "--version "* | "-v "*) ;;
*)
	set -- --standalone "$@"
	;;
esac
exec "$OPENCODE_LAUNCHER_BINARY" "$@"
