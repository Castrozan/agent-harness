REX_TERMINAL_BLOCK_CREATOR = "com.superlogical.terminal"


def windows_of_session_view(view: dict | None) -> list[dict]:
    return (view or {}).get("windows") or []
