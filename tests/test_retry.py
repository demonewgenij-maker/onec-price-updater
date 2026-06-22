from __future__ import annotations

import pytest

from pricebot.retry import TransientError, retry_on_transient


class TestRetryOnTransient:
    def test_success_on_first_attempt(self):
        """If the function succeeds immediately, it should be called exactly once."""
        call_count = 0

        def fn():
            nonlocal call_count
            call_count += 1
            return "ok"

        result = retry_on_transient(fn, max_attempts=3, base_delay=0.0)
        assert result == "ok"
        assert call_count == 1

    def test_retries_on_transient_404_and_succeeds(self):
        """A transient 404 should trigger retries; success on 3rd attempt is accepted."""
        attempts = []

        def fn():
            attempts.append(1)
            if len(attempts) < 3:
                raise TransientError("not found", status_code=404)
            return "recovered"

        result = retry_on_transient(fn, max_attempts=4, base_delay=0.0)
        assert result == "recovered"
        assert len(attempts) == 3

    def test_retries_on_5xx(self):
        """500-series errors should trigger retries."""
        attempts = []

        def fn():
            attempts.append(1)
            if len(attempts) == 1:
                raise TransientError("server error", status_code=503)
            return "ok"

        result = retry_on_transient(fn, max_attempts=3, base_delay=0.0)
        assert result == "ok"
        assert len(attempts) == 2

    def test_does_not_retry_on_400(self):
        """400 Bad Request is a permanent client error and must not be retried."""
        attempts = []

        def fn():
            attempts.append(1)
            raise TransientError("bad request", status_code=400)

        with pytest.raises(TransientError) as exc_info:
            retry_on_transient(fn, max_attempts=5, base_delay=0.0)

        assert exc_info.value.status_code == 400
        # Must have been called exactly once — no retry for permanent errors.
        assert len(attempts) == 1

    def test_does_not_retry_on_401(self):
        """401 Unauthorised is permanent; retrying it would be pointless."""
        attempts = []

        def fn():
            attempts.append(1)
            raise TransientError("unauthorised", status_code=401)

        with pytest.raises(TransientError):
            retry_on_transient(fn, max_attempts=5, base_delay=0.0)

        assert len(attempts) == 1

    def test_exhausts_attempts_and_raises(self):
        """If all attempts fail with transient errors, the last error is re-raised."""
        def fn():
            raise TransientError("keep failing", status_code=500)

        with pytest.raises(TransientError) as exc_info:
            retry_on_transient(fn, max_attempts=3, base_delay=0.0)

        assert exc_info.value.status_code == 500

    def test_attempt_count_matches_max_attempts(self):
        """Exactly max_attempts calls should be made before giving up."""
        attempts = []

        def fn():
            attempts.append(1)
            raise TransientError("fail", status_code=502)

        with pytest.raises(TransientError):
            retry_on_transient(fn, max_attempts=4, base_delay=0.0)

        assert len(attempts) == 4

    def test_non_transient_exception_propagates_immediately(self):
        """Non-TransientError exceptions (e.g. ValueError) must propagate without retry."""
        attempts = []

        def fn():
            attempts.append(1)
            raise ValueError("unexpected")

        with pytest.raises(ValueError):
            retry_on_transient(fn, max_attempts=5, base_delay=0.0)

        assert len(attempts) == 1

    def test_return_value_passed_through(self):
        """The return value of fn should be forwarded to the caller unchanged."""
        def fn() -> dict:
            return {"status": "ok", "count": 42}

        result = retry_on_transient(fn, base_delay=0.0)
        assert result == {"status": "ok", "count": 42}
