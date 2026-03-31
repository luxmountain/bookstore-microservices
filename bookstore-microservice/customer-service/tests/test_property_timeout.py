# Feature: bookstore-microservice, Property 20: Timeout on inter-service calls
"""
Property-based test for timeout enforcement on inter-service calls.

**Validates: Requirements 13.1**

Property 20: For any inter-service REST call, the calling service should apply
a timeout of no more than 5 seconds.
"""

import sys
import os
from unittest.mock import patch, MagicMock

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

# Strategy for random HTTP methods used in inter-service calls
http_methods = st.sampled_from(["GET", "POST", "PUT", "DELETE", "PATCH"])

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
@given(method=http_methods, url=random_urls)
def test_timeout_enforcement(method, url):
    """
    For any random method/url combination, when the downstream service times out,
    resilient_request should:
    1. Raise ServiceUnavailableError
    2. Pass timeout=5 to requests.request on every attempt
    """
    # Reset circuit breaker state to avoid interference between test runs
    _circuit_breakers.clear()

    with patch("app.resilience.requests.request") as mock_request, \
         patch("app.resilience.time.sleep"):  # avoid real delays from retry backoff

        # Simulate a slow downstream service that always times out
        mock_request.side_effect = requests.exceptions.Timeout("Connection timed out")

        try:
            resilient_request(method, url)
            # Should never reach here
            assert False, "resilient_request should have raised ServiceUnavailableError"
        except ServiceUnavailableError:
            pass  # Expected

        # Verify timeout=5 was passed on every call attempt (3 total: 1 + 2 retries)
        for call in mock_request.call_args_list:
            _, kwargs = call
            assert "timeout" in kwargs, "timeout parameter must be set"
            assert kwargs["timeout"] <= 5, (
                f"Timeout must be ≤5 seconds, got {kwargs['timeout']}"
            )
