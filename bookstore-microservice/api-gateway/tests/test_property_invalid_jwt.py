# Feature: bookstore-microservice, Property 19: Invalid JWT returns 401
"""
Property-based test for invalid JWT returning 401 Unauthorized.

**Validates: Requirements 12.3**

Property 19: For any request with an invalid or expired JWT_Token, the
API_Gateway should return a 401 Unauthorized response without forwarding
to any backend service.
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

from app.views import SERVICE_ROUTES


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

JWT_SECRET = settings.JWT_SECRET_KEY
WRONG_SECRET = "completely-wrong-secret-key"

service_prefixes = st.sampled_from(sorted(SERVICE_ROUTES.keys()))


# ---------------------------------------------------------------------------
# Strategies
# ---------------------------------------------------------------------------

# Strategy 1: Expired tokens (valid structure but exp in the past)
expired_tokens = st.builds(
    lambda uid, email, ago: jwt.encode(
        {"user_id": uid, "email": email, "exp": int(time.time()) - ago},
        JWT_SECRET,
        algorithm="HS256",
    ),
    uid=st.integers(min_value=1, max_value=100_000),
    email=st.from_regex(r"[a-z]{3,10}@[a-z]{3,8}\.(com|org|net)", fullmatch=True),
    ago=st.integers(min_value=10, max_value=86400),
)

# Strategy 2: Tokens signed with the wrong secret
wrong_secret_tokens = st.builds(
    lambda uid, email: jwt.encode(
        {"user_id": uid, "email": email, "exp": int(time.time()) + 3600},
        WRONG_SECRET,
        algorithm="HS256",
    ),
    uid=st.integers(min_value=1, max_value=100_000),
    email=st.from_regex(r"[a-z]{3,10}@[a-z]{3,8}\.(com|org|net)", fullmatch=True),
)

# Strategy 3: Random garbage strings as tokens
garbage_tokens = st.text(
    alphabet=st.characters(whitelist_categories=("L", "N", "P", "S")),
    min_size=1,
    max_size=200,
)

# Combined strategy picking from all three kinds of invalid tokens
invalid_tokens = st.one_of(expired_tokens, wrong_secret_tokens, garbage_tokens)


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

class TestInvalidJWTReturns401(HypothesisTestCase):
    """Property 19 – Invalid JWT returns 401."""

    @h_settings(max_examples=100, suppress_health_check=[HealthCheck.too_slow])
    @given(token=expired_tokens, prefix=service_prefixes)
    def test_expired_jwt_returns_401_no_forwarding(self, token, prefix):
        """
        For any expired JWT, the API Gateway should return 401 and
        resilient_request should NOT be called (no forwarding).
        """
        with patch("app.views.resilient_request") as mock_req:
            response = self.client.get(
                f"/api/{prefix}/",
                HTTP_AUTHORIZATION=f"Bearer {token}",
            )

            self.assertEqual(response.status_code, 401)
            mock_req.assert_not_called()

    @h_settings(max_examples=100, suppress_health_check=[HealthCheck.too_slow])
    @given(token=wrong_secret_tokens, prefix=service_prefixes)
    def test_wrong_secret_jwt_returns_401_no_forwarding(self, token, prefix):
        """
        For any JWT signed with the wrong secret, the API Gateway should
        return 401 and resilient_request should NOT be called.
        """
        with patch("app.views.resilient_request") as mock_req:
            response = self.client.get(
                f"/api/{prefix}/",
                HTTP_AUTHORIZATION=f"Bearer {token}",
            )

            self.assertEqual(response.status_code, 401)
            mock_req.assert_not_called()

    @h_settings(max_examples=100, suppress_health_check=[HealthCheck.too_slow])
    @given(token=garbage_tokens, prefix=service_prefixes)
    def test_garbage_token_returns_401_no_forwarding(self, token, prefix):
        """
        For any random garbage string used as a token, the API Gateway
        should return 401 and resilient_request should NOT be called.
        """
        with patch("app.views.resilient_request") as mock_req:
            response = self.client.get(
                f"/api/{prefix}/",
                HTTP_AUTHORIZATION=f"Bearer {token}",
            )

            self.assertEqual(response.status_code, 401)
            mock_req.assert_not_called()
