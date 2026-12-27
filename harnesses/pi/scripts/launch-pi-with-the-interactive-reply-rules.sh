#!/usr/bin/env bash
set -euo pipefail

piIsAnsweringAHumanAtTheKeyboard() {
	case "${1:-}" in
	install | remove | uninstall | update | list | config | auth)
		return 1
		;;
	esac

	local previousArgument=""
	local argument
	for argument in "$@"; do
		case "$argument" in
		-p | --print | --export | --list-models | -v | --version | -h | --help)
			return 1
			;;
		esac
		if [ "$previousArgument" = "--mode" ] && [ "$argument" != "text" ]; then
			return 1
		fi
		previousArgument="$argument"
	done

	return 0
}

if piIsAnsweringAHumanAtTheKeyboard "$@"; then
	if [[ -n "${PI_INTERACTIVE_REPLY_RULES_REFRESH:-}" ]]; then
		"$PI_INTERACTIVE_REPLY_RULES_REFRESH" || true
	fi
	export AGENT_INTERACTIVE_PREFERENCES_PATH="$PI_INTERACTIVE_REPLY_RULES_FILE"
	arguments=("$@")
	if (($# >= 6)) && [[ ${arguments[$# - 4]} == --append-system-prompt &&
		${arguments[$# - 3]} == "$PI_INTERACTIVE_REPLY_RULES_FILE" &&
		${arguments[$# - 2]} == --extension &&
		${arguments[$# - 1]} == "$PI_HUMAN_REPLY_GUARD_EXTENSION" ]]; then
		exec "$PI_UNWRAPPED_BINARY" "$@"
	fi
	exec "$PI_UNWRAPPED_BINARY" \
		--append-system-prompt "$PI_INTERACTIVE_REPLY_RULES_FILE" \
		--extension "$PI_HUMAN_REPLY_GUARD_EXTENSION" \
		"$@"
fi

exec "$PI_UNWRAPPED_BINARY" "$@"
