"""One patient way to ask a city's server for something, shared by every portal reader.

City portals shed load: NYC's Socrata answers about one request in three with an instant 503
on a busy day, ArcGIS Online answers 429 inside a 200, and DNS blips happen. A long first read
makes hundreds of calls, so four quick tries is not enough. Every reader goes through `call`,
which waits longer after each failure (2, 4, 8 ... up to 90 seconds, a little jitter so the
cities' jobs do not retry in step) and honours a Retry-After header.

A query the portal rejects as malformed (400) is not retried: it would be rejected again. A
refusal (401, 403) is not retried either, by rule: a refusal is a refusal.
"""
from __future__ import annotations

import random
import time
from collections.abc import Callable
from typing import Any, TypeVar

import httpx

T = TypeVar("T")

TRIES = 7
MAX_WAIT = 90.0


class SourceError(RuntimeError):
    """The city's server did not give us usable data."""


class Retry(Exception):
    """Raised by a reader's check: the answer was unusable but may be fine next time."""


def wait_for(attempt: int, response: httpx.Response | None = None) -> float:
    """Seconds to wait before try `attempt + 1`."""
    wait = min(MAX_WAIT, 2.0 ** (attempt + 1)) + random.uniform(0, 1)
    if response is not None:
        after = response.headers.get("retry-after", "")
        if after.strip().isdigit():
            wait = max(wait, min(float(after), 300.0))
    return wait


def retryable(status: int) -> bool:
    return status == 429 or status >= 500


def call(
    client: httpx.Client,
    url: str,
    params: dict[str, Any] | None,
    check: Callable[[httpx.Response], T],
    *,
    tries: int = TRIES,
    sleep: Callable[[float], None] | None = None,
) -> T:
    """GET `url` until `check` accepts the answer, or give up with a SourceError.

    `check` sees every answer that is not a 429 or 5xx. It returns the parsed result, raises
    Retry to try again, or raises SourceError to stop at once.
    """
    sleep = sleep or time.sleep
    last = ""
    for attempt in range(tries):
        response = None
        try:
            response = client.get(url, params=params)
            if retryable(response.status_code):
                last = f"HTTP {response.status_code}: {response.text[:200]}"
            else:
                return check(response)
        except Retry as e:
            last = str(e)
        except (httpx.HTTPError, ValueError) as e:
            # Connection refused, DNS failure, timeout, or a body that is not JSON.
            last = f"{type(e).__name__}: {e}"
        if attempt < tries - 1:
            sleep(wait_for(attempt, response))
    raise SourceError(f"Could not read {url} after {tries} tries ({last}).")


def give_up_on(response: httpx.Response, url: str) -> None:
    """Stop at once on a malformed query or a refusal; otherwise let the caller decide."""
    if response.status_code in (400, 401, 403, 404, 409):
        raise SourceError(f"Could not read {url} (HTTP {response.status_code}: {response.text[:200]}).")


def json_ok(url: str) -> Callable[[httpx.Response], Any]:
    """A check for a plain JSON answer: stop on a refusal, retry anything else that is not a 200."""
    def check(r: httpx.Response) -> Any:
        give_up_on(r, url)
        if r.status_code != 200:
            raise Retry(f"HTTP {r.status_code}: {r.text[:200]}")
        return r.json()
    return check
