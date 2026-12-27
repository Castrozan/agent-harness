#!/usr/bin/env bash

source "$(dirname "${BASH_SOURCE[0]}")/../../folder-scoped-tools/folder-scope.sh"

folderScopeArguments=()
codexSessionFolder="$PWD"
codexPreviousArgument=""
for argument in "$@"; do
	[[ "$argument" == -- ]] && break
	case "$codexPreviousArgument" in
	-C | --cd) codexSessionFolder="$argument" ;;
	esac
	case "$argument" in
	--cd=*) codexSessionFolder="${argument#--cd=}" ;;
	-C?*) codexSessionFolder="${argument#-C}" ;;
	esac
	codexPreviousArgument="$argument"
done

codexConfiguration="${CODEX_HOME:-$HOME/.codex}/config.toml"
if [[ -f "$codexConfiguration" ]] && folderIsOutsideToolScope "$codexSessionFolder"; then
	mapfile -t folderScopeArguments < <(
		"$FOLDER_SCOPED_TOOLS_JQ" -Rrn --slurpfile scope "$FOLDER_SCOPED_TOOLS_FILE" '
			[inputs | capture("^\\[(?<table>plugins|mcp_servers)\\.\"?(?<name>[^\\].\"]+)")]
			| unique[]
			| select(
				if .table == "plugins"
				then .name | split("@")[1] | IN($scope[0].marketplaces[])
				else .name | IN($scope[0].toolServers[])
				end
			)
			| "--config", "\(.table).\(.name).enabled=false"
		' "$codexConfiguration"
	)
fi
