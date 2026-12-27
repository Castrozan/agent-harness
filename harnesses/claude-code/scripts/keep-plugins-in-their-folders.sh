#!/usr/bin/env bash

source "$(dirname "${BASH_SOURCE[0]}")/../../folder-scoped-tools/folder-scope.sh"

if [ -f "$HOME/.claude/settings.json" ] && folderIsOutsideToolScope "$PWD"; then
	pluginsOutsideTheirFolders="$(
		"$FOLDER_SCOPED_TOOLS_JQ" -c --slurpfile scope "$FOLDER_SCOPED_TOOLS_FILE" '
			(.enabledPlugins // {})
			| with_entries(select(.key | split("@")[1] | IN($scope[0].marketplaces[])) | .value = false)
		' "$HOME/.claude/settings.json"
	)"
	if [ -n "$pluginsOutsideTheirFolders" ] && [ "$pluginsOutsideTheirFolders" != "{}" ]; then
		callerSettings='{}'
		remainingArguments=()
		for argument in "$@"; do
			if [ "${previousArgument-}" = "--settings" ]; then
				callerSettings="$argument"
			elif [[ $argument == --settings=* ]]; then
				callerSettings="${argument#--settings=}"
			elif [ "$argument" != "--settings" ]; then
				remainingArguments+=("$argument")
			fi
			previousArgument="$argument"
		done
		if [ -f "$callerSettings" ]; then
			callerSettings="$(<"$callerSettings")"
		fi
		if mergedSettings="$("$FOLDER_SCOPED_TOOLS_JQ" -c --argjson plugins "$pluginsOutsideTheirFolders" \
			'{enabledPlugins: $plugins} * .' <<<"$callerSettings")"; then
			set -- --settings "$mergedSettings" "${remainingArguments[@]}"
		fi
	fi
fi
