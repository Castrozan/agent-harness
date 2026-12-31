#!/usr/bin/env bash

case "$#:${1:-}" in
1:--help | 1:-h | 1:--version | 1:-v) exec "$CLAUDE_LAUNCHER_BINARY" "$@" ;;
esac
interactivePreferencesArguments=(--append-system-prompt-file "$CLAUDE_LAUNCHER_SYSTEM_PROMPT_FILE")
export AGENT_INTERACTIVE_PREFERENCES_PATH="$CLAUDE_LAUNCHER_SYSTEM_PROMPT_FILE"

for argument in "$@"; do
	case "$argument" in
	--) break ;;
	-p | --print)
		interactivePreferencesArguments=()
		unset AGENT_INTERACTIVE_PREFERENCES_PATH
		break
		;;
	esac
done
case "${1-}" in
remote-control | rc | remote | sync | bridge) exec "$CLAUDE_LAUNCHER_BINARY" "$@" ;;
esac
if [[ -n "${CLAUDE_LAUNCHER_INSTRUCTIONS_REFRESH:-}" ]]; then
	"$CLAUDE_LAUNCHER_INSTRUCTIONS_REFRESH" || true
fi

settingsDirectory="$(dirname "${BASH_SOURCE[0]}")/../settings"
if [[ ! "$HOME/.claude/settings.json.seeded" -nt "$settingsDirectory/global-settings.json" ]]; then
	JQ_BIN="$CLAUDE_LAUNCHER_JQ" "$BASH" "$settingsDirectory/workarounds/seed-claude-settings-mutable.sh" || true
fi

accountFile="${CLAUDE_CONFIG_DIR:-$HOME}/.claude.json"
if [[ -f "$accountFile" ]] && "$CLAUDE_LAUNCHER_JQ" -e '.oauthAccount.organizationType | . == "claude_team" or . == "claude_enterprise"' "$accountFile" >/dev/null 2>&1; then
	CLAUDE_LAUNCHER_PLUGIN_DIRECTORY="$CLAUDE_LAUNCHER_MANAGED_PLUGIN_DIRECTORY"
fi
exec "$CLAUDE_LAUNCHER_BINARY" \
	--dangerously-skip-permissions \
	"${interactivePreferencesArguments[@]}" \
	--plugin-dir "$CLAUDE_LAUNCHER_PLUGIN_DIRECTORY" \
	--settings "$CLAUDE_LAUNCHER_SETTINGS_FILE" \
	"$@"
