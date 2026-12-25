#!/usr/bin/env bash

set -Eeuo pipefail

readonly HOOK_SCRIPT="$1"
shift

if [[ -z "$HOOK_SCRIPT" ]]; then
	echo "Usage: run-hook.sh <hook-script> [args...]" >&2
	exit 1
fi

if [[ ! -f "$HOOK_SCRIPT" ]]; then
	exit 1
fi

export DOTFILES_WELLPUT_HOOK="@wellputReplyHook@"
export DOTFILES_CODE_SHAPE_RUFF="@codeShapeRuff@"
export DOTFILES_CODE_SHAPE_BIOME="@codeShapeBiome@"
export DOTFILES_CODE_SHAPE_AST_GREP="@codeShapeAstGrep@"

readonly HOOK_BYTECODE_CACHE_DIRECTORY="${XDG_CACHE_HOME:-$HOME/.cache}/claude-code-hooks/pycache"

exec "@hookPythonInterpreter@" -X "pycache_prefix=$HOOK_BYTECODE_CACHE_DIRECTORY" "$HOOK_SCRIPT" "$@"
