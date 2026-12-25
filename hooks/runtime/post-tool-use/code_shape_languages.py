from __future__ import annotations

PYTHON_EXTENSIONS = frozenset({".py"})
JAVASCRIPT_EXTENSIONS = frozenset(
    {".ts", ".tsx", ".mts", ".cts", ".js", ".jsx", ".mjs", ".cjs"}
)
ANALYZED_EXTENSIONS = PYTHON_EXTENSIONS | JAVASCRIPT_EXTENSIONS
