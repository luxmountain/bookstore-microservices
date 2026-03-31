# Feature: bookstore-microservice, Property 18: Valid JWT forwarding
"""
Property-based test for valid JWT forwarding through the API Gateway.

**Validates: Requirements 12.1, 12.2**

Property 18: For any request with a valid JWT_Token, the API_Gateway should
validate the token and forward the request to the target service with user
identity information extracted from the token.
"""

import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "service.settings")

import django
django.setup()

import jwt
from unittest.mock import patch
from django.conf import settings

from hypothesis import given, settings as h_settings, HealthCheck
from hypothesis import strategies as st
from hypothesis.extra.django import TestCase as HypothesisTestCase

from app.views import ApiProxyView, SERVICE_ROUTES


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

JWT_SECRET = settings.JWT_SECRET_KEY


class MockResponse:
    """Minimal mock for requests.Response returned by resilient_request."""

    def __init__(self, status_code=200, content=b'{"ok": true}', content_type="application/json"):
        self.status_code = status_code
        self.content = content
        self.headers = {"Content-Type": content_type}


# ---------------------------------------------------------------------------
# Strategies
# ---------------------------------------------------------------------------

user_ids = st.integers(min_value=1, max_value=100_000)
emails = st.from_regex(r"[a-z]{3,10}@[a-z]{3,8}\.(com|org|net)", fullmatch=True)
service_prefixes = st.sampled_from(sorted(SERVICE_ROUTES.keys()))


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

class TestValidJWTForwarding(HypothesisTestCase):
    """Property 18 – Valid JWT forwarding."""

    @h_settings(max_examples=100, suppress_health_check=[HealthCheck.too_slow])
    @given(user_id=user_ids, email=emails, prefix=service_prefixes)
    def test_valid_jwt_is_forwarded_with_user_identity(self, user_id, email, prefix):
        """
        For any random valid JWT containing a user_id and email, the API
        Gateway should:
        1. Forward the request to the backend (resilient_request is called)
        2. Attach user_identity with the correct user_id and email to the request
        """
        payload = {
            "user_id": user_id,
            "email": email,
            "exp": int(time.time()) + 3600,
        }
        token = jwt.encode(payload, JWT_SECRET, algorithm="HS256")
        path = f"{prefix}/"

        # Capture the request object inside the view to inspect user_identity
        original_dispatch = ApiProxyView.dispatch
        captured = {}

        def capturing_dispatch(self_view, request, *args, **kwargs):
            captured["user_identity"] = getattr(request, "user_identity", None)
            return original_dispatch(self_view, request, *args, **kwargs)

        with patch("app.views.resilient_request") as mock_req, \
             patch.object(ApiProxyView, "dispatch", capturing_dispatch):
            mock_req.return_value = MockResponse()

            response = self.client.get(
                f"/api/{path}",
                HTTP_AUTHORIZATION=f"Bearer {token}",
            )

            # 1. Request is forwarded – resilient_request was called
            mock_req.assert_called_once()

            # 2. Response is 200 (proxied from mock backend)
            self.assertEqual(response.status_code, 200)

            # 3. user_identity was correctly extracted from the JWT
            self.assertIn("user_identity", captured)
            identity = captured["user_identity"]
            self.assertIsNotNone(identity)
            self.assertEqual(identity["user_id"], user_id)
            self.assertEqual(identity["email"], email)
