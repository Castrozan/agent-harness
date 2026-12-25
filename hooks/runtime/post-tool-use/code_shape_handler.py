from __future__ import annotations

import os

from changed_file_paths import collect_changed_file_paths
from hook_dispatch import HandlerResult

ANALYZED_EXTENSIONS = frozenset(
    {".py", ".js", ".jsx", ".mjs", ".cjs", ".ts", ".tsx", ".mts", ".cts"}
    | {".sh", ".bash", ".nix", ".lua", ".rs", ".java", ".swift"}
)


def _is_analyzed(file_path: str) -> bool:
    return os.path.splitext(file_path)[1].lower() in ANALYZED_EXTENSIONS


def _combined_advice(session_id: str, file_paths: list[str]) -> str:
    from pathlib import Path

    from code_shape_review import advice_for

    advice = [advice_for(session_id, Path(file_path)) for file_path in file_paths]
    return "\n\n".join(filter(None, advice))


def handle(hook_input: dict) -> HandlerResult | None:
    analyzed_paths = list(filter(_is_analyzed, collect_changed_file_paths(hook_input)))
    if not analyzed_paths:
        return None
    advice = _combined_advice(hook_input.get("session_id", ""), analyzed_paths)
    return HandlerResult(additional_context=advice) if advice else None
