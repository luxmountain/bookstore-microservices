# Feature: bookstore-microservice, Property 15: Recommendations return a list
"""
Property-based test for Recommender_AI_Service recommendations return a list.

**Validates: Requirements 8.1**

Property 15: For any customer_id, requesting recommendations from the
Recommender_AI_Service should return a list of book_ids. When no customer
data exists, the service returns default book_ids [1, 2, 3, 4, 5].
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

from app.models import Recommendation


# ---------------------------------------------------------------------------
# Strategies
# ---------------------------------------------------------------------------

customer_ids = st.integers(min_value=1, max_value=1_000_000)

book_id_lists = st.lists(
    st.integers(min_value=1, max_value=1_000_000),
    min_size=1,
    max_size=20,
)


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

class TestRecommendationsReturnList(HypothesisTestCase):
    """Property 15 – Recommendations return a list."""

    def setUp(self):
        super().setUp()
        self.api_client = APIClient()

    @settings(max_examples=100, suppress_health_check=[HealthCheck.too_slow])
    @given(customer_id=customer_ids)
    def test_recommendations_return_list_default(self, customer_id):
        """
        For any random customer_id with no stored recommendation data,
        the endpoint should return a response containing a list of book_ids
        (defaults to [1, 2, 3, 4, 5]).
        """
        resp = self.api_client.get(f"/recommendations/{customer_id}/")

        self.assertEqual(resp.status_code, 200)
        data = resp.data

        # Response must contain customer_id and book_ids
        self.assertIn("customer_id", data)
        self.assertIn("book_ids", data)
        self.assertEqual(data["customer_id"], customer_id)

        # book_ids must be a list
        self.assertIsInstance(data["book_ids"], list)

        # Each element in book_ids must be an integer
        for bid in data["book_ids"]:
            self.assertIsInstance(bid, int)

        # With no stored data, defaults should be returned
        self.assertEqual(data["book_ids"], [1, 2, 3, 4, 5])

    @settings(max_examples=100, suppress_health_check=[HealthCheck.too_slow])
    @given(customer_id=customer_ids, book_ids=book_id_lists)
    def test_recommendations_return_list_with_stored_data(self, customer_id, book_ids):
        """
        For any random customer_id with stored recommendation data,
        the endpoint should return the stored book_ids as a list.
        """
        # Store a recommendation for this customer
        Recommendation.objects.filter(customer_id=customer_id).delete()
        Recommendation.objects.create(customer_id=customer_id, book_ids=book_ids)

        resp = self.api_client.get(f"/recommendations/{customer_id}/")

        self.assertEqual(resp.status_code, 200)
        data = resp.data

        # Response must contain customer_id and book_ids
        self.assertIn("customer_id", data)
        self.assertIn("book_ids", data)
        self.assertEqual(data["customer_id"], customer_id)

        # book_ids must be a list
        self.assertIsInstance(data["book_ids"], list)

        # Each element in book_ids must be an integer
        for bid in data["book_ids"]:
            self.assertIsInstance(bid, int)

        # The returned list should match what was stored
        self.assertEqual(data["book_ids"], book_ids)
