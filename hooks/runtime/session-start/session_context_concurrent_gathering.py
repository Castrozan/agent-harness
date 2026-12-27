from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor


def start_gathering(callables_by_key):
    executor = ThreadPoolExecutor(max_workers=max(1, len(callables_by_key)))
    futures_by_key = {
        key: executor.submit(gatherer) for key, gatherer in callables_by_key.items()
    }
    executor.shutdown(wait=False)
    return lambda: {key: future.result() for key, future in futures_by_key.items()}


def gather_concurrently(callables_by_key):
    return start_gathering(callables_by_key)()
