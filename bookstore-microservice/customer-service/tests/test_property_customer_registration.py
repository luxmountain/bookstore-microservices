# Feature: bookstore-microservice, Property 1: Customer registration round-trip
"""
Property-based test for customer registration round-trip.

**Validates: Requirements 1.1, 1.2**

Property 1: For any valid customer data (non-empty name, unique email),
creating a customer via the Customer_Service and then retrieving it should
return the same name and email, and the Customer_Service should have triggered
a cart creation call to the Cart_Service with the new customer's ID.
"""

import os
import sys
import django

# Ensure the customer-service root is on the path and Django is configured
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "service.settings")
django.setup()

from unittest.mock import patch, MagicMock

from hypothesis import given, settings, HealthCheck
from hypothesis import strategies as st
from hypothesis.extra.django import TestCase as HypothesisTestCase
from rest_framework.test import APIClient

from app.models import Customer


# ---------------------------------------------------------------------------
# Strategies
# ---------------------------------------------------------------------------

_ascii_lower = "abcdefghijklmnopqrstuvwxyz"
_digits = "0123456789"

# Non-empty names: printable ASCII strings, stripped (Django CharField strips whitespace)
names = st.text(
    alphabet=_ascii_lower + _digits + " ",
    min_size=1,
    max_size=100,
).map(lambda s: s.strip()).filter(lambda s: len(s) > 0)

# Email local parts – strict ASCII alphanumeric to always pass Django EmailField
email_locals = st.text(
    alphabet=_ascii_lower + _digits,
    min_size=1,
    max_size=20,
).filter(lambda s: s[0].isalpha())

email_domains = st.sampled_from(["example.com", "test.org", "mail.net", "demo.io"])


def _make_email(local: str, domain: str, uid: int) -> str:
    """Build a unique email by embedding a uid."""
    return f"{local}{uid}@{domain}"


# ---------------------------------------------------------------------------
# Test
# ---------------------------------------------------------------------------

class TestCustomerRegistrationRoundTrip(HypothesisTestCase):
    """Property 1 – customer registration round-trip."""

    # Counter to guarantee email uniqueness across hypothesis examples
    _uid = 0

    def setUp(self):
        super().setUp()
        self.api_client = APIClient()

    @settings(max_examples=100, suppress_health_check=[HealthCheck.too_slow])
    @given(
        name=names,
        local=email_locals,
        domain=email_domains,
    )
    def test_customer_registration_round_trip(self, name, local, domain):
        """
        For any valid (name, email), POST /customers/ should:
        1. Return 201 with matching name and email.
        2. GET /customers/{id}/ should return the same data.
        3. resilient_request should have been called to create a cart.
        """
        TestCustomerRegistrationRoundTrip._uid += 1
        email = _make_email(local, domain, TestCustomerRegistrationRoundTrip._uid)

        mock_response = MagicMock()
        mock_response.status_code = 201
        mock_response.raise_for_status = MagicMock()

        with patch("app.views.resilient_request", return_value=mock_response) as mock_rr:
            # --- CREATE ---
            create_resp = self.api_client.post(
                "/customers/",
                {"name": name, "email": email},
                format="json",
            )
            self.assertEqual(create_resp.status_code, 201, create_resp.data)

            created = create_resp.data
            self.assertEqual(created["name"], name)
            self.assertEqual(created["email"], email)
            self.assertIn("id", created)

            customer_id = created["id"]

            # --- Verify cart creation call ---
            mock_rr.assert_called_once()
            call_args = mock_rr.call_args
            self.assertEqual(call_args[0][0], "POST")  # method
            self.assertIn("/carts/", call_args[0][1])   # url
            self.assertEqual(
                call_args[1]["json"]["customer_id"],
                customer_id,
            )

            # --- RETRIEVE ---
            get_resp = self.api_client.get(f"/customers/{customer_id}/")
            self.assertEqual(get_resp.status_code, 200, get_resp.data)

            retrieved = get_resp.data
            self.assertEqual(retrieved["name"], name)
            self.assertEqual(retrieved["email"], email)
            self.assertEqual(retrieved["id"], customer_id)
