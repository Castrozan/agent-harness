#!/usr/bin/env bash
set -Eeuo pipefail

MESSAGE="${1:-Done}"
SEND_MOBILE=false
TARGET_URL=""
SCRIPT_DIRECTORY="$(cd "${BASH_SOURCE[0]%/*}" && pwd)"

shift || true
while [[ $# -gt 0 ]]; do
	case "$1" in
	--mobile)
		SEND_MOBILE=true
		shift
		;;
	--open)
		TARGET_URL="${2:-}"
		shift
		shift || true
		;;
	*) shift ;;
	esac
done

XDG_RUNTIME_DIR="/run/user/$(id -u)"
DBUS_SESSION_BUS_ADDRESS="unix:path=${XDG_RUNTIME_DIR}/bus"
export XDG_RUNTIME_DIR DBUS_SESSION_BUS_ADDRESS

CLICK_WAIT_SECONDS=43200

deliver_desktop_notification_and_open_target_when_clicked() {
	local invoked_action=""
	read -r -t "$CLICK_WAIT_SECONDS" invoked_action < <(
		exec notify-send -h int:suppress-sound:1 -a "Claude Code" -A "default=Open" "Claude Code" "$MESSAGE" 2>/dev/null
	) || true
	if [[ "$invoked_action" == "default" ]]; then
		python3 "${SCRIPT_DIRECTORY}/open_notification_target.py" "$TARGET_URL" || true
	fi
	kill -INT "${!:-}" 2>/dev/null || true
}

deliver_desktop_notification_and_open_target_when_clicked </dev/null &>/dev/null &
disown

if [[ "$SEND_MOBILE" == true ]]; then
	NTFY_TOPIC="${NTFY_TOPIC:-@notifyTopic@}"
	curl -sf -H "Title: Claude Code" -H "Priority: 3" -d "$MESSAGE" "ntfy.sh/${NTFY_TOPIC}" &>/dev/null || true
fi
