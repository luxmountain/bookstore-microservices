"""
Shared resilience module for inter-service REST communication.

Provides:
- CircuitBreaker: Opens after consecutive failures to prevent cascading failures.
- resilient_request: HTTP wrapper with timeout, retry, and circuit breaker integration.
- ServiceUnavailableError: Raised when a downstream service is unreachable.
"""

import time
import requests


class ServiceUnavailableError(Exception):
    """Raised when a downstream service is unreachable or the circuit breaker is open."""
    pass


class CircuitBreaker:
    """
    Circuit breaker that opens after `failure_threshold` consecutive failures
    and stays open for `cooldown_seconds` before allowing a retry.
    """

    def __init__(self, failure_threshold=3, cooldown_seconds=30):
        self.failure_threshold = failure_threshold
        self.cooldown_seconds = cooldown_seconds
        self._failure_count = 0
        self._opened_at = None

    @property
    def is_open(self):
        if self._failure_count >= self.failure_threshold:
            if self._opened_at is not None:
                elapsed = time.time() - self._opened_at
                if elapsed >= self.cooldown_seconds:
                    # Cooldown expired — allow a retry (half-open)
                    return False
            return True
        return False

    def record_failure(self):
        self._failure_count += 1
        if self._failure_count >= self.failure_threshold and self._opened_at is None:
            self._opened_at = time.time()

    def record_success(self):
        self._failure_count = 0
        self._opened_at = None


# Module-level circuit breakers keyed by host to track failures per downstream service.
_circuit_breakers = {}


def _get_circuit_breaker(url):
    """Return a CircuitBreaker instance for the host extracted from the URL."""
    from urllib.parse import urlparse
    host = urlparse(url).netloc
    if host not in _circuit_breakers:
        _circuit_breakers[host] = CircuitBreaker()
    return _circuit_breakers[host]


def resilient_request(method, url, **kwargs):
    """
    Make an HTTP request with timeout, retry, and circuit breaker protection.

    - Timeout: 5 seconds per attempt.
    - Retries: Up to 2 retries (3 total attempts) with exponential backoff (1s, 2s).
    - Circuit breaker: Checked before each attempt; opens after 3 consecutive failures.

    Raises:
        ServiceUnavailableError: If the circuit is open or all retries are exhausted.

    Returns:
        requests.Response on success.
    """
    cb = _get_circuit_breaker(url)
    max_retries = 2
    backoff_delays = [1, 2]

    kwargs.setdefault("timeout", 5)

    for attempt in range(max_retries + 1):
        if cb.is_open:
            raise ServiceUnavailableError(
                f"Circuit breaker is open for {url}. Service unavailable."
            )

        try:
            response = requests.request(method, url, **kwargs)
            response.raise_for_status()
            cb.record_success()
            return response
        except (requests.exceptions.Timeout, requests.exceptions.ConnectionError,
                requests.exceptions.HTTPError) as exc:
            cb.record_failure()
            if attempt < max_retries:
                time.sleep(backoff_delays[attempt])
            else:
                raise ServiceUnavailableError(
                    f"Service at {url} unavailable after {max_retries + 1} attempts: {exc}"
                ) from exc
