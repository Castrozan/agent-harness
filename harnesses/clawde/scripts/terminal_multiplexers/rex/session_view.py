REX_TERMINAL_BLOCK_CREATOR = "com.superlogical.terminal"


def windows_of_session_view(view: dict | None) -> list[dict]:
    return (view or {}).get("windows") or []


def blocks_in_window(window: dict):
    for layer in window.get("layers") or []:
        yield from layer.get("blocks") or []


def terminal_blocks_in_session_view(view: dict | None):
    for window in windows_of_session_view(view):
        for block in blocks_in_window(window):
            if block.get("creator_name") == REX_TERMINAL_BLOCK_CREATOR:
                yield block["block_id"], window.get("label")
