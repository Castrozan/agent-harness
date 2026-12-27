#!/usr/bin/env bash

folderIsOutsideToolScope() {
	local folder
	[ -f "${FOLDER_SCOPED_TOOLS_FILE:-}" ] || return 1
	folder="$(cd "$1" 2>/dev/null && pwd -P)" || return 1
	"$FOLDER_SCOPED_TOOLS_JQ" -e --arg folder "$folder/" --arg home "$HOME/" \
		'any(.folders[]; . as $scoped | $folder | startswith($home + $scoped + "/")) | not' \
		"$FOLDER_SCOPED_TOOLS_FILE" >/dev/null 2>&1
	case "$?" in
	0) return 0 ;;
	1) return 1 ;;
	esac
	echo "Cannot read $FOLDER_SCOPED_TOOLS_FILE, so folder-scoped tools load in every folder." >&2
	return 1
}
