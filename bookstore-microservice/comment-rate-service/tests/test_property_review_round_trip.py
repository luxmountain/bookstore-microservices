# Feature: bookstore-microservice, Property 13: Review creation and retrieval round-trip
"""
Property-based test for Comment_Rate_Service review creation and retrieval round-trip.

**Validates: Requirements 7.1, 7.2, 7.4**

Property 13: For any valid review data (book_id, customer_id, rating 1-5, comment),
creating a review and then querying reviews by book_id should include the created
review with all fields (book_id, customer_id, rating, comment, created_at).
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

book_ids = st.integers(min_value=1, max_value=1_000_000)
customer_ids = st.integers(min_value=1, max_value=1_000_000)
ratings = st.integers(min_value=1, max_value=5)
comments = st.text(
    alphabet=st.characters(whitelist_categories=("L", "N", "P")),
    min_size=1,
    max_size=200,
)


# ---------------------------------------------------------------------------
# Test
# ---------------------------------------------------------------------------

class TestReviewCreationRetrievalRoundTrip(HypothesisTestCase):
    """Property 13 – Review creation and retrieval round-trip."""

    def setUp(self):
        super().setUp()
        self.api_client = APIClient()

    @settings(max_examples=100, suppress_health_check=[HealthCheck.too_slow])
    @given(
        book_id=book_ids,
        customer_id=customer_ids,
        rating=ratings,
        comment=comments,
    )
    def test_review_creation_and_retrieval_round_trip(self, book_id, customer_id, rating, comment):
        """
        Create a review with random valid data, then query by book_id and
        verify the created review appears with all expected fields.
        """
        # Create review
        create_resp = self.api_client.post(
            "/reviews/",
            {
                "book_id": book_id,
                "customer_id": customer_id,
                "rating": rating,
                "comment": comment,
            },
            format="json",
        )

        self.assertEqual(create_resp.status_code, 201, create_resp.data)

        created = create_resp.data
        review_id = created["id"]

        # Verify all fields present in creation response
        self.assertEqual(created["book_id"], book_id)
        self.assertEqual(created["customer_id"], customer_id)
        self.assertEqual(created["rating"], rating)
        self.assertEqual(created["comment"], comment)
        self.assertIn("created_at", created)
        self.assertIsNotNone(created["created_at"])

        # Retrieve reviews by book_id
        get_resp = self.api_client.get(f"/reviews/?book_id={book_id}")
        self.assertEqual(get_resp.status_code, 200)

        reviews = get_resp.data
        matching = [r for r in reviews if r["id"] == review_id]
        self.assertEqual(len(matching), 1, f"Expected exactly 1 review with id={review_id}")

        retrieved = matching[0]
        self.assertEqual(retrieved["book_id"], book_id)
        self.assertEqual(retrieved["customer_id"], customer_id)
        self.assertEqual(retrieved["rating"], rating)
        self.assertEqual(retrieved["comment"], comment)
        self.assertIn("created_at", retrieved)
        self.assertIsNotNone(retrieved["created_at"])
