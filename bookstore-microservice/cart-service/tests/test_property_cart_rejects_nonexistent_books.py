# Feature: bookstore-microservice, Property 9: Cart rejects non-existent books
"""
Property-based test for Cart_Service rejecting non-existent books.

**Validates: Requirements 5.3**

Property 9: For any book_id that does not exist in the Book_Service,
attempting to add it to a cart should return an error indicating the book
was not found, and the cart should remain unchanged.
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


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _mock_book_not_found_response():
    """Return a mock response simulating a 404 from Book_Service."""
    resp = MagicMock()
    resp.status_code = 404
    resp.json.return_value = {"detail": "Not found."}
    return resp


# ---------------------------------------------------------------------------
# Test
# ---------------------------------------------------------------------------

class TestCartRejectsNonExistentBooks(HypothesisTestCase):
    """Property 9 – Cart rejects non-existent books."""

    def setUp(self):
        super().setUp()
        self.api_client = APIClient()

    @settings(max_examples=100, suppress_health_check=[HealthCheck.too_slow])
    @given(
        customer_id=customer_ids,
        book_id=book_ids,
        quantity=quantities,
    )
    def test_cart_rejects_nonexistent_books(self, customer_id, book_id, quantity):
        """
        CREATE cart -> attempt ADD item with non-existent book (mock 404)
        -> verify error returned -> VIEW cart -> verify cart is unchanged (empty).
        """
        # 1. CREATE cart
        resp = self.api_client.post("/carts/", {"customer_id": customer_id}, format="json")
        self.assertEqual(resp.status_code, 201, resp.data)
        cart_id = resp.data["id"]

        # 2. Attempt to ADD cart item with non-existent book (mock Book_Service 404)
        with patch("app.views.resilient_request", return_value=_mock_book_not_found_response()):
            resp = self.api_client.post(
                "/cart-items/",
                {"cart": cart_id, "book_id": book_id, "quantity": quantity},
                format="json",
            )

        # 3. Verify error response
        self.assertEqual(resp.status_code, 400, resp.data)
        self.assertIn("error", resp.data)
        self.assertEqual(resp.data["error"], "Book not found.")

        # 4. VIEW cart – should still be empty (no item was created)
        resp = self.api_client.get(f"/carts/{customer_id}/")
        self.assertEqual(resp.status_code, 200, resp.data)
        self.assertEqual(resp.data["items"], [])
