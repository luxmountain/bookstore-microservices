# Feature: bookstore-microservice, Property 8: Cart item lifecycle round-trip
"""
Property-based test for Cart_Service cart item lifecycle round-trip.

**Validates: Requirements 5.1, 5.2, 5.4, 5.5, 5.6**

Property 8: For any customer with a cart and any valid book (confirmed by
Book_Service), adding a cart item, viewing the cart, updating the item
quantity, viewing again, and then removing the item should: show the item
after adding, reflect the updated quantity after update, and not include
the item after removal.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "service.settings")

import django
django.setup()

from unittest.mock import patch, MagicMock

from hypothesis import given, settings, HealthCheck
from hypothesis import strategies as st
from hypothesis.extra.django import TestCase as HypothesisTestCase
from rest_framework.test import APIClient


# ---------------------------------------------------------------------------
# Strategies
# ---------------------------------------------------------------------------

customer_ids = st.integers(min_value=1, max_value=1_000_000)
book_ids = st.integers(min_value=1, max_value=1_000_000)
quantities = st.integers(min_value=1, max_value=10_000)
updated_quantities = st.integers(min_value=1, max_value=10_000)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _mock_book_response():
    """Return a mock response simulating a successful Book_Service lookup."""
    resp = MagicMock()
    resp.status_code = 200
    resp.json.return_value = {"id": 1, "title": "Test", "author": "A", "price": "9.99", "stock": 10}
    resp.raise_for_status = MagicMock()
    return resp


# ---------------------------------------------------------------------------
# Test
# ---------------------------------------------------------------------------

class TestCartItemLifecycleRoundTrip(HypothesisTestCase):
    """Property 8 – Cart item lifecycle round-trip."""

    def setUp(self):
        super().setUp()
        self.api_client = APIClient()

    @settings(max_examples=100, suppress_health_check=[HealthCheck.too_slow])
    @given(
        customer_id=customer_ids,
        book_id=book_ids,
        quantity=quantities,
        new_quantity=updated_quantities,
    )
    def test_cart_item_lifecycle_round_trip(self, customer_id, book_id, quantity, new_quantity):
        """
        CREATE cart -> ADD item (mock book service) -> VIEW cart -> UPDATE item
        -> VIEW cart -> REMOVE item -> VIEW cart (item gone).
        """
        # 1. CREATE cart
        resp = self.api_client.post("/carts/", {"customer_id": customer_id}, format="json")
        self.assertEqual(resp.status_code, 201, resp.data)
        cart_id = resp.data["id"]

        # 2. ADD cart item (mock Book_Service to return 200)
        with patch("app.views.resilient_request", return_value=_mock_book_response()):
            resp = self.api_client.post(
                "/cart-items/",
                {"cart": cart_id, "book_id": book_id, "quantity": quantity},
                format="json",
            )
        self.assertEqual(resp.status_code, 201, resp.data)
        item_id = resp.data["id"]
        self.assertEqual(resp.data["book_id"], book_id)
        self.assertEqual(resp.data["quantity"], quantity)

        # 3. VIEW cart – item should be present
        resp = self.api_client.get(f"/carts/{customer_id}/")
        self.assertEqual(resp.status_code, 200, resp.data)
        items = resp.data["items"]
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["book_id"], book_id)
        self.assertEqual(items[0]["quantity"], quantity)

        # 4. UPDATE cart item quantity
        resp = self.api_client.put(
            f"/cart-items/{item_id}/",
            {"cart": cart_id, "book_id": book_id, "quantity": new_quantity},
            format="json",
        )
        self.assertEqual(resp.status_code, 200, resp.data)
        self.assertEqual(resp.data["quantity"], new_quantity)

        # 5. VIEW cart – quantity should be updated
        resp = self.api_client.get(f"/carts/{customer_id}/")
        self.assertEqual(resp.status_code, 200, resp.data)
        items = resp.data["items"]
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["quantity"], new_quantity)

        # 6. REMOVE cart item
        resp = self.api_client.delete(f"/cart-items/{item_id}/")
        self.assertEqual(resp.status_code, 204)

        # 7. VIEW cart – item should be gone
        resp = self.api_client.get(f"/carts/{customer_id}/")
        self.assertEqual(resp.status_code, 200, resp.data)
        self.assertEqual(resp.data["items"], [])
