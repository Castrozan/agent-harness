#!/usr/bin/env bash

if [ -f "$CLAUDE_MARKETPLACE_FOLDERS_FILE" ] && [ -f "$HOME/.claude/settings.json" ]; then
	pluginsOutsideTheirFolders="$(
		"$CLAUDE_JQ" -nc \
			--arg currentFolder "$(pwd -P)/" \
			--arg home "$HOME/" \
			--slurpfile marketplaceFolders "$CLAUDE_MARKETPLACE_FOLDERS_FILE" \
			--slurpfile userSettings "$HOME/.claude/settings.json" '
			[$marketplaceFolders[0] | to_entries[]
				| select(any(.value[]; . as $folder | $currentFolder | startswith($home + $folder + "/")) | not)
				| .key] as $marketplacesOutside
			| ($userSettings[0].enabledPlugins // {})
			| with_entries(select(.key | split("@")[1] | IN($marketplacesOutside[])) | .value = false)'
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
		if mergedSettings="$("$CLAUDE_JQ" -c --argjson plugins "$pluginsOutsideTheirFolders" \
			'{enabledPlugins: $plugins} * .' <<<"$callerSettings")"; then
			set -- --settings "$mergedSettings" "${remainingArguments[@]}"
		fi
	fi
fi
