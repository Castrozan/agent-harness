import re

RENDERED_LINE_LIMIT = 240
DEFAULT_EVENT_COUNT = 20
REDACTED = "[redacted]"
BEARER_PATTERN = re.compile(r"(?i)\b(bearer\s+)[A-Za-z0-9._~+/=-]+")
KEYED_SECRET_PATTERN = re.compile(
    r"(?i)([\w-]*(?:token|secret|password|passwd|api[_-]?key|authorization|credential"
    r"|private[_-]?key|access[_-]?key)[\w-]*[\"']?\s*[=:]\s*[\"']?)"
    r"(?!\[redacted\])[^\s\"',;&]+"
)
BARE_SECRET_PATTERN = re.compile(
    r"\b(?:eyJ[\w-]+\.[\w-]+\.[\w-]+|sk-[\w-]{16,}|gh[pousr]_\w{20,}"
    r"|github_pat_\w{20,}|glpat-[\w-]{16,}|xox[abprs]-[\w-]{10,}|AKIA[A-Z0-9]{16})"
)


def redact(text: str) -> str:
    without_bearer = BEARER_PATTERN.sub(rf"\1{REDACTED}", text)
    without_keyed = KEYED_SECRET_PATTERN.sub(rf"\1{REDACTED}", without_bearer)
    return BARE_SECRET_PATTERN.sub(REDACTED, without_keyed)


def clip(text: str, limit: int) -> str:
    return text if len(text) <= limit else text[: limit - 1] + "…"


def one_line(text: str, limit: int = RENDERED_LINE_LIMIT) -> str:
    return clip(redact(" ".join(str(text).split())), limit)


def format_duration(seconds: float) -> str:
    whole = max(int(seconds), 0)
    if whole < 60:
        return f"{whole}s"
    minutes, remainder = divmod(whole, 60)
    return f"{minutes}m{remainder:02d}s"
