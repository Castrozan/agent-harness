#!/usr/bin/env bash
set -euo pipefail

joined_path="$1"
shift
core_rules_directory="$(cd "$(dirname "${BASH_SOURCE[0]}")/../core-rules" && pwd)"

mkdir -p "$(dirname "$joined_path")"
staged_path="$(mktemp "$joined_path.XXXXXX")"
trap 'rm -f "$staged_path"' EXIT

for source_path in "$@"; do
	cat "$source_path"
	printf '\n'
done | sed -E "s#\]\(([a-z./-]*/)?core\.md#](${core_rules_directory}/core.md#g" >"$staged_path"

if ! cmp -s "$staged_path" "$joined_path"; then
	chmod 644 "$staged_path"
	mv -f "$staged_path" "$joined_path"
fi
