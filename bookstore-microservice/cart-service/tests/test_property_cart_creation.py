# Feature: bookstore-microservice, Property 2: Cart creation round-trip
"""
Property-based test for Cart_Service cart creation round-trip.

**Validates: Requirements 1.3**

Property 2: For any valid customer_id, creating a cart via the Cart_Service
and then retrieving the cart by customer_id should return an empty cart
associated with that customer_id.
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

customer_ids = st.integers(min_value=1, max_value=1_000_000)


# ---------------------------------------------------------------------------
# Test
# ---------------------------------------------------------------------------

class TestCartCreationRoundTrip(HypothesisTestCase):
    """Property 2 – Cart creation round-trip."""

    def setUp(self):
        super().setUp()
        self.api_client = APIClient()

    @settings(max_examples=100, suppress_health_check=[HealthCheck.too_slow])
    @given(customer_id=customer_ids)
    def test_cart_creation_round_trip(self, customer_id):
        """
        CREATE cart -> RETRIEVE by customer_id -> verify empty cart.
        """
        # 1. CREATE via POST /carts/ – verify 201
        resp = self.api_client.post(
            "/carts/",
            {"customer_id": customer_id},
            format="json",
        )
        self.assertEqual(resp.status_code, 201, resp.data)
        self.assertEqual(resp.data["customer_id"], customer_id)
        self.assertIn("created_at", resp.data)

        # 2. RETRIEVE via GET /carts/{customer_id}/ – verify 200
        resp = self.api_client.get(f"/carts/{customer_id}/")
        self.assertEqual(resp.status_code, 200, resp.data)
        self.assertEqual(resp.data["customer_id"], customer_id)

        # 3. Verify the cart is empty (no items)
        self.assertEqual(resp.data["items"], [])
