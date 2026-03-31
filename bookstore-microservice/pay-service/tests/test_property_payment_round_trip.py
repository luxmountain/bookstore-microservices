# Feature: bookstore-microservice, Property 12: Payment and shipment creation round-trip
"""
Property-based test for Pay_Service payment creation round-trip.

**Validates: Requirements 6.4, 6.5**

Property 12: For any valid payment data (order_id, amount), creating a
payment via the Pay_Service and then retrieving it should return the
same data with a valid status.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "service.settings")

import django
django.setup()

from hypothesis import given, settings, HealthCheck
from hypothesis import strategies as st
from hypothesis.extra.django import TestCase as HypothesisTestCase
from rest_framework.test import APIClient


# ---------------------------------------------------------------------------
# Strategies
# ---------------------------------------------------------------------------

order_ids = st.integers(min_value=1, max_value=1_000_000)
amounts = st.decimals(min_value=0.01, max_value=99999.99, places=2, allow_nan=False, allow_infinity=False)


# ---------------------------------------------------------------------------
# Test
# ---------------------------------------------------------------------------

class TestPaymentCreationRoundTrip(HypothesisTestCase):
    """Property 12 – Payment creation round-trip."""

    def setUp(self):
        super().setUp()
        self.api_client = APIClient()

    @settings(max_examples=100, suppress_health_check=[HealthCheck.too_slow])
    @given(order_id=order_ids, amount=amounts)
    def test_payment_round_trip(self, order_id, amount):
        """
        Create a payment with random valid data, then retrieve it by id
        and verify all fields match.
        """
        # POST to create
        create_resp = self.api_client.post(
            "/payments/",
            {"order_id": order_id, "amount": str(amount)},
            format="json",
        )
        self.assertEqual(create_resp.status_code, 201, create_resp.data)

        payment_id = create_resp.data["id"]

        # GET to retrieve
        get_resp = self.api_client.get(f"/payments/{payment_id}/")
        self.assertEqual(get_resp.status_code, 200, get_resp.data)

        # Verify round-trip data matches
        self.assertEqual(get_resp.data["order_id"], order_id)
        self.assertEqual(str(get_resp.data["amount"]), str(amount))
        self.assertIn(get_resp.data["status"], ["Pending", "Completed", "Failed"])
        self.assertEqual(get_resp.data["status"], "Pending")
        self.assertIn("created_at", get_resp.data)
