#!/usr/bin/env bash

source "$(dirname "${BASH_SOURCE[0]}")/../../folder-scoped-tools/folder-scope.sh"

grokHomeInsideFolders="$HOME/.local/state/grok-in-scoped-folders"
if [[ "${GROK_HOME:-}" == "$grokHomeInsideFolders" ]]; then
	unset GROK_HOME GROK_AUTH_PATH
fi

grokSessionFolder="$PWD"
grokPreviousArgument=""
for argument in "$@"; do
	[[ "$argument" == -- ]] && break
	[[ "$grokPreviousArgument" == --cwd ]] && grokSessionFolder="$argument"
	[[ "$argument" == --cwd=* ]] && grokSessionFolder="${argument#--cwd=}"
	grokPreviousArgument="$argument"
done

case "${1:-}" in
login | logout | mcp | plugin | setup | update) ;;
*)
	if [[ -z "${GROK_HOME:-}" ]] && ! folderIsOutsideToolScope "$grokSessionFolder"; then
		if "$GROK_LAUNCHER_PYTHON" "$(dirname "${BASH_SOURCE[0]}")/prepare_home_inside_folders.py" "$HOME/.grok" "$grokHomeInsideFolders"; then
			export GROK_HOME="$grokHomeInsideFolders"
			export GROK_AUTH_PATH="$HOME/.grok/auth.json"
		else
			echo "Cannot prepare $grokHomeInsideFolders, so folder-scoped tools stay off in this folder." >&2
		fi
	fi
	;;
esac
exec "$GROK_LAUNCHER_BINARY" "$@"
