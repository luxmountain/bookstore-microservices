# Feature: bookstore-microservice, Property 14: Invalid rating rejection
"""
Property-based test for Comment_Rate_Service invalid rating rejection.

**Validates: Requirements 7.3**

Property 14: For any integer rating outside the range 1-5, submitting a review
to the Comment_Rate_Service should return a validation error and not create a
review record.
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

from app.models import Review


# ---------------------------------------------------------------------------
# Strategies
# ---------------------------------------------------------------------------

# Integers outside the valid 1-5 range
invalid_ratings = st.one_of(
    st.integers(max_value=0),
    st.integers(min_value=6),
)

book_ids = st.integers(min_value=1, max_value=1_000_000)
customer_ids = st.integers(min_value=1, max_value=1_000_000)
comments = st.text(
    alphabet=st.characters(whitelist_categories=("L", "N", "P", "Z")),
    min_size=1,
    max_size=200,
)


# ---------------------------------------------------------------------------
# Test
# ---------------------------------------------------------------------------

class TestInvalidRatingRejection(HypothesisTestCase):
    """Property 14 – Invalid rating rejection."""

    def setUp(self):
        super().setUp()
        self.api_client = APIClient()

    @settings(max_examples=100, suppress_health_check=[HealthCheck.too_slow])
    @given(
        book_id=book_ids,
        customer_id=customer_ids,
        rating=invalid_ratings,
        comment=comments,
    )
    def test_invalid_rating_returns_400_and_no_record_created(
        self, book_id, customer_id, rating, comment
    ):
        """
        Submit a review with a rating outside 1-5, verify 400 error
        and that no Review record is persisted.
        """
        count_before = Review.objects.count()

        resp = self.api_client.post(
            "/reviews/",
            {
                "book_id": book_id,
                "customer_id": customer_id,
                "rating": rating,
                "comment": comment,
            },
            format="json",
        )

        # Must be rejected
        self.assertEqual(
            resp.status_code,
            400,
            f"Expected 400 for rating={rating}, got {resp.status_code}: {resp.data}",
        )

        # No new record should exist
        count_after = Review.objects.count()
        self.assertEqual(
            count_after,
            count_before,
            f"Review count changed from {count_before} to {count_after} for invalid rating={rating}",
        )
