"""
Rate-limited HTTP session that respects SEC's 10-req/s policy.
"""

from __future__ import annotations

import os
import time

import requests

from ._constants import (
    DEFAULT_HEADERS,
    DEFAULT_USER_AGENT,
    REQUEST_DELAY_SECONDS,
    REQUEST_TIMEOUT_SECONDS,
)


class SECSession:
    """
    Thin wrapper around ``requests.Session`` that:

    * injects the mandatory ``User-Agent`` header,
    * enforces a minimum delay between requests,
    * raises on HTTP errors automatically.
    """

    def __init__(self, user_agent: str | None = None) -> None:
        ua = user_agent or os.getenv("SEC_USER_AGENT", DEFAULT_USER_AGENT)
        self._session = requests.Session()
        self._session.headers.update({**DEFAULT_HEADERS, "User-Agent": ua})
        self._last_ts: float = 0.0

    # -- internal ------------------------------------------------------------

    def _wait(self) -> None:
        gap = time.time() - self._last_ts
        if gap < REQUEST_DELAY_SECONDS:
            time.sleep(REQUEST_DELAY_SECONDS - gap)
        self._last_ts = time.time()

    # -- public API -----------------------------------------------------------

    def get(self, url: str, **kwargs) -> requests.Response:
        """GET with rate-limiting and auto-raise."""
        self._wait()
        resp = self._session.get(url, timeout=REQUEST_TIMEOUT_SECONDS, **kwargs)
        resp.raise_for_status()
        return resp

    def get_json(self, url: str, **kwargs) -> dict:
        """GET and parse JSON."""
        return self.get(url, **kwargs).json()

    def close(self) -> None:
        self._session.close()

    # -- context manager ------------------------------------------------------

    def __enter__(self) -> "SECSession":
        return self

    def __exit__(self, *exc) -> None:
        self.close()
