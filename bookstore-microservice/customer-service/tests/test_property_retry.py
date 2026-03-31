# Feature: bookstore-microservice, Property 21: Retry on failure
"""
Property-based test for retry behavior on inter-service calls.

**Validates: Requirements 13.2**

Property 21: For any failed inter-service REST call, the calling service should
retry the request up to 2 additional times before returning an error, resulting
in a maximum of 3 total attempts.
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
def test_retry_on_failure(method, url):
    """
    For any random method/url combination, when the downstream service always
    raises a ConnectionError, resilient_request should:
    1. Raise ServiceUnavailableError
    2. Have called requests.request exactly 3 times (1 original + 2 retries)
    """
    # Reset circuit breaker state to avoid interference between test runs
    _circuit_breakers.clear()

    with patch("app.resilience.requests.request") as mock_request, \
         patch("app.resilience.time.sleep"):  # avoid real delays from retry backoff

        # Simulate a downstream service that always fails with ConnectionError
        mock_request.side_effect = requests.exceptions.ConnectionError(
            "Connection refused"
        )

        try:
            resilient_request(method, url)
            assert False, "resilient_request should have raised ServiceUnavailableError"
        except ServiceUnavailableError:
            pass  # Expected

        # Verify exactly 3 total attempts: 1 original + 2 retries
        assert mock_request.call_count == 3, (
            f"Expected exactly 3 attempts (1 original + 2 retries), "
            f"got {mock_request.call_count}"
        )
