#!/usr/bin/env bash
set -euo pipefail

seconds_away="${1:-60}"

seconds_since_last_input() {
	/usr/sbin/ioreg -c IOHIDSystem -r -d 1 -k HIDIdleTime |
		/usr/bin/awk -F' = ' '/"HIDIdleTime"/ { print int($2 / 1000000000); exit }'
}

while idle="$(seconds_since_last_input)" && ((idle < seconds_away)); do
	sleep "$((seconds_away - idle))"
done
echo "no keyboard or pointer input for ${idle}s"
