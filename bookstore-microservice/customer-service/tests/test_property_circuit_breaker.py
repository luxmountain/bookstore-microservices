# Feature: bookstore-microservice, Property 22: Circuit breaker opens after threshold
"""
Property-based test for circuit breaker behavior on inter-service calls.

**Validates: Requirements 13.3**

Property 22: For any downstream service that has failed consecutively beyond the
configured threshold, the calling service should open the circuit breaker and return
a fallback response without making further calls for the cooldown period.
"""

import sys
import os
from unittest.mock import patch

import requests
from hypothesis import given, settings, HealthCheck
from hypothesis import strategies as st

# Ensure the app module is importable
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.resilience import (
    resilient_request,
    ServiceUnavailableError,
    _circuit_breakers,
)

# Strategy for random URLs representing downstream services
random_urls = st.builds(
    lambda host, port, path: f"http://{host}:{port}/{path}/",
    host=st.sampled_from([
        "customer-service", "book-service", "cart-service",
        "order-service", "pay-service", "ship-service",
        "catalog-service", "comment-rate-service",
    ]),
    port=st.sampled_from([8001, 8002, 8003, 8004, 8005, 8006, 8007, 8008]),
    path=st.text(
        alphabet=st.characters(whitelist_categories=("Ll",), whitelist_characters="-"),
        min_size=1,
        max_size=20,
    ),
)


@settings(max_examples=100, suppress_health_check=[HealthCheck.too_slow])
@given(url=random_urls)
def test_circuit_breaker_opens_after_threshold(url):
    """
    For any random URL, when the downstream service fails consecutively:
    1. The first resilient_request call makes 3 attempts (1 + 2 retries),
       each recording a failure — totalling 3 failures, which meets the threshold.
    2. A subsequent resilient_request call should immediately raise
       ServiceUnavailableError WITHOUT making any requests.request calls
       (the circuit breaker is open).
    """
    # Reset circuit breaker state to avoid interference between examples
    _circuit_breakers.clear()

    with patch("app.resilience.requests.request") as mock_request, \
         patch("app.resilience.time.sleep"):  # avoid real delays from retry backoff

        # Phase 1: Trigger enough failures to open the circuit breaker.
        # One failed resilient_request call = 3 attempts = 3 recorded failures.
        # The circuit breaker threshold is 3, so the breaker opens after this call.
        mock_request.side_effect = requests.exceptions.ConnectionError(
            "Connection refused"
        )

        try:
            resilient_request("GET", url)
            assert False, "resilient_request should have raised ServiceUnavailableError"
        except ServiceUnavailableError:
            pass  # Expected — all 3 attempts failed

        # Verify 3 attempts were made (1 original + 2 retries)
        assert mock_request.call_count == 3, (
            f"Expected 3 attempts to open the circuit, got {mock_request.call_count}"
        )

        # Phase 2: Circuit should now be open. Reset the mock to track new calls.
        mock_request.reset_mock()

        try:
            resilient_request("GET", url)
            assert False, (
                "resilient_request should have raised ServiceUnavailableError "
                "because the circuit breaker is open"
            )
        except ServiceUnavailableError as exc:
            # Verify the error message indicates the circuit breaker is open
            assert "circuit breaker" in str(exc).lower() or "Circuit breaker" in str(exc), (
                f"Expected circuit breaker error message, got: {exc}"
            )

        # The critical assertion: NO additional requests.request calls were made
        # because the circuit breaker short-circuited the request.
        assert mock_request.call_count == 0, (
            f"Expected 0 requests.request calls when circuit is open, "
            f"got {mock_request.call_count}"
        )
