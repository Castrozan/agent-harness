import http.client
import json
import time
from collections.abc import Sequence
from pathlib import Path

API_HOST = "artificialanalysis.ai"
LANGUAGE_MODELS_PATH = "/api/v2/language/models/free"
HTTP_OK = 200
CACHE_LIFETIME_SECONDS = 24 * 60 * 60
MAXIMUM_PAGES = 20
REQUEST_TIMEOUT_SECONDS = 20
FETCH_FAILURES = (
    OSError,
    http.client.HTTPException,
    ValueError,
    AttributeError,
    TypeError,
)


class CurveDataUnavailable(Exception):
    pass


def fetch_page(
    connection: http.client.HTTPSConnection, api_key: str, page: int
) -> dict:
    connection.request(
        "GET", f"{LANGUAGE_MODELS_PATH}?page={page}", headers={"x-api-key": api_key}
    )
    response = connection.getresponse()
    payload = response.read()
    if response.status != HTTP_OK:
        raise OSError(f"Artificial Analysis answered HTTP {response.status}")
    body = json.loads(payload)
    if not isinstance(body, dict):
        raise ValueError("Artificial Analysis answered without an object")
    return body


def fetch_entries(api_key: str) -> list[object]:
    connection = http.client.HTTPSConnection(API_HOST, timeout=REQUEST_TIMEOUT_SECONDS)
    entries: list[object] = []
    try:
        for page in range(1, MAXIMUM_PAGES + 1):
            body = fetch_page(connection, api_key, page)
            entries.extend(body.get("data") or [])
            if not (body.get("pagination") or {}).get("has_more"):
                break
    finally:
        connection.close()
    return entries


def read_cached_entries(cache_file: Path) -> list[object] | None:
    try:
        entries = json.loads(cache_file.read_text())
    except (OSError, ValueError):
        return None
    return entries if isinstance(entries, list) else None


def is_fresh(cache_file: Path) -> bool:
    try:
        return time.time() - cache_file.stat().st_mtime < CACHE_LIFETIME_SECONDS
    except OSError:
        return False


def read_api_key(api_key_file: Path) -> str:
    try:
        return api_key_file.read_text().strip()
    except OSError:
        return ""


def fetched_entries(api_key_file: Path) -> list[object]:
    api_key = read_api_key(api_key_file)
    if not api_key:
        raise CurveDataUnavailable(f"no Artificial Analysis API key at {api_key_file}")
    try:
        entries = fetch_entries(api_key)
    except FETCH_FAILURES as failure:
        raise CurveDataUnavailable(f"benchmark fetch failed: {failure}") from failure
    if not entries:
        raise CurveDataUnavailable("benchmark fetch returned no models")
    return entries


def write_cache(cache_file: Path, entries: Sequence[object]) -> None:
    cache_file.parent.mkdir(parents=True, exist_ok=True)
    temporary_file = cache_file.with_suffix(".partial")
    temporary_file.write_text(json.dumps(entries))
    temporary_file.replace(cache_file)


def current_entries(cache_file: Path, api_key_file: Path) -> list[object]:
    cached = read_cached_entries(cache_file)
    if cached is not None and is_fresh(cache_file):
        return cached
    try:
        entries = fetched_entries(api_key_file)
    except CurveDataUnavailable:
        if cached is None:
            raise
        return cached
    write_cache(cache_file, entries)
    return entries
