# Feature: bookstore-microservice, Property 16: API Gateway routes to correct service
"""
Property-based test for API Gateway routing to the correct backend service.

**Validates: Requirements 9.1**

Property 16: For any URL path defined in the gateway routing configuration,
the API_Gateway should forward the request to the correct backend microservice
based on the path prefix.
"""

import os
import sys
import time
import json

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "service.settings")

import django
django.setup()

import jwt
from unittest.mock import patch, MagicMock
from django.conf import settings
from django.test import RequestFactory

from hypothesis import given, settings as h_settings, HealthCheck
from hypothesis import strategies as st
from hypothesis.extra.django import TestCase as HypothesisTestCase

from app.views import ApiProxyView, SERVICE_ROUTES


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

JWT_SECRET = settings.JWT_SECRET_KEY


def _make_valid_token():
    """Create a valid JWT token for authenticating /api/* requests."""
    payload = {
        "user_id": 1,
        "email": "test@example.com",
        "exp": int(time.time()) + 3600,
    }
    return jwt.encode(payload, JWT_SECRET, algorithm="HS256")


class MockResponse:
    """Minimal mock for requests.Response returned by resilient_request."""

    def __init__(self, status_code=200, content=b'{"ok": true}', content_type="application/json"):
        self.status_code = status_code
        self.content = content
        self.headers = {"Content-Type": content_type}


# ---------------------------------------------------------------------------
# Strategies
# ---------------------------------------------------------------------------

# Draw a random prefix from the actual SERVICE_ROUTES keys
service_prefixes = st.sampled_from(sorted(SERVICE_ROUTES.keys()))

# Random sub-path segments to append after the prefix
sub_path_segments = st.lists(
    st.from_regex(r"[a-z0-9]+", fullmatch=True),
    min_size=0,
    max_size=3,
)


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

class TestApiGatewayRouting(HypothesisTestCase):
    """Property 16 – API Gateway routes to correct service."""

    def setUp(self):
        super().setUp()
        self.factory = RequestFactory()
        self.token = _make_valid_token()

    @h_settings(max_examples=100, suppress_health_check=[HealthCheck.too_slow])
    @given(prefix=service_prefixes, segments=sub_path_segments)
    def test_gateway_routes_to_correct_backend(self, prefix, segments):
        """
        For any random URL prefix drawn from SERVICE_ROUTES keys and any
        random sub-path, the API Gateway should forward the request to the
        backend service URL that matches the prefix in SERVICE_ROUTES.
        """
        # Build the full path: e.g. "books/some/sub/path"
        full_path = "/".join([prefix] + segments) + "/"

        expected_base_url = SERVICE_ROUTES[prefix]
        expected_backend_url = f"{expected_base_url}/{full_path}"

        with patch("app.views.resilient_request") as mock_req:
            mock_req.return_value = MockResponse()

            request = self.factory.get(
                f"/api/{full_path}",
                HTTP_AUTHORIZATION=f"Bearer {self.token}",
            )
            response = ApiProxyView.as_view()(request, path=full_path)

            # The proxy should have called resilient_request exactly once
            mock_req.assert_called_once()

            call_args = mock_req.call_args
            actual_method = call_args[0][0]
            actual_url = call_args[0][1]

            # Method should be 'get' (matching the request method)
            self.assertEqual(actual_method, "get")

            # The URL should start with the correct backend service base URL
            self.assertTrue(
                actual_url.startswith(expected_base_url),
                f"Expected URL to start with {expected_base_url}, got {actual_url}",
            )

            # The full backend URL should match exactly
            self.assertEqual(actual_url, expected_backend_url)

            # The response should be 200 (proxied from mock)
            self.assertEqual(response.status_code, 200)
