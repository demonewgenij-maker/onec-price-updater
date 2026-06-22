from __future__ import annotations

import time
from collections.abc import Callable
from typing import TypeVar

T = TypeVar("T")

# HTTP status codes that indicate a transient server-side condition worth retrying.
# 404 is included because 1C HTTP-services occasionally return 404 during
# configuration reload (the endpoint exists but the module is temporarily unloaded).
_TRANSIENT_CODES = frozenset({404, 429, 500, 502, 503, 504})


class TransientError(Exception):
    """Raised by callers to signal that the call should be retried."""

    def __init__(self, message: str, status_code: int) -> None:
        super().__init__(message)
        self.status_code = status_code


def retry_on_transient(
    fn: Callable[[], T],
    *,
    max_attempts: int = 4,
    base_delay: float = 1.0,
    backoff_factor: float = 2.0,
) -> T:
    """Call *fn* and retry on TransientError with exponential back-off.

    Only status codes in _TRANSIENT_CODES trigger a retry; other 4xx errors
    (e.g. 400 Bad Request, 401 Unauthorised) are permanent and propagate
    immediately — retrying them would just spam the server.

    Args:
        fn: Zero-argument callable that either returns a value or raises
            TransientError (with a .status_code attribute).
        max_attempts: Total number of attempts (first try + retries).
        base_delay: Seconds to wait before the second attempt.
                    Pass 0.0 in tests to make retries instantaneous.
        backoff_factor: Multiplied with base_delay after each failure.

    Returns:
        The return value of *fn* on the first successful call.

    Raises:
        TransientError: If all attempts are exhausted.
        Any other exception raised by *fn* immediately (no retry).
    """
    delay = base_delay
    last_exc: TransientError | None = None

    for attempt in range(1, max_attempts + 1):
        try:
            return fn()
        except TransientError as exc:
            if exc.status_code not in _TRANSIENT_CODES:
                # Permanent client error — do not retry.
                raise
            last_exc = exc
            if attempt < max_attempts:
                time.sleep(delay)
                delay *= backoff_factor

    # All attempts exhausted; re-raise the last transient error.
    raise last_exc  # type: ignore[misc]
