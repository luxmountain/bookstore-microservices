# Feature: bookstore-microservice, Property 12: Payment and shipment creation round-trip
"""
Property-based test for Ship_Service shipment creation round-trip.

**Validates: Requirements 6.4, 6.5**

Property 12: For any valid shipment data (order_id, shipping_method),
creating a shipment via the Ship_Service and then retrieving it should
return the same data with a valid status.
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
shipping_methods = st.sampled_from(["standard", "express", "overnight", "pickup", "freight"])


# ---------------------------------------------------------------------------
# Test
# ---------------------------------------------------------------------------

class TestShipmentCreationRoundTrip(HypothesisTestCase):
    """Property 12 – Shipment creation round-trip."""

    def setUp(self):
        super().setUp()
        self.api_client = APIClient()

    @settings(max_examples=100, suppress_health_check=[HealthCheck.too_slow])
    @given(order_id=order_ids, shipping_method=shipping_methods)
    def test_shipment_round_trip(self, order_id, shipping_method):
        """
        Create a shipment with random valid data, then retrieve it by id
        and verify all fields match.
        """
        # POST to create
        create_resp = self.api_client.post(
            "/shipments/",
            {"order_id": order_id, "shipping_method": shipping_method},
            format="json",
        )
        self.assertEqual(create_resp.status_code, 201, create_resp.data)

        shipment_id = create_resp.data["id"]

        # GET to retrieve
        get_resp = self.api_client.get(f"/shipments/{shipment_id}/")
        self.assertEqual(get_resp.status_code, 200, get_resp.data)

        # Verify round-trip data matches
        self.assertEqual(get_resp.data["order_id"], order_id)
        self.assertEqual(get_resp.data["shipping_method"], shipping_method)
        self.assertIn(get_resp.data["status"], ["Pending", "Shipped", "Delivered"])
        self.assertEqual(get_resp.data["status"], "Pending")
        self.assertIn("created_at", get_resp.data)
