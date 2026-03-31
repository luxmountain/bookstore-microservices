# Feature: bookstore-microservice, Property 5: Book validation rejects incomplete data
"""
Property-based test for Book_Service validation of incomplete data.

**Validates: Requirements 2.5**

Property 5: For any subset of required book fields (title, author, price, stock)
that is missing at least one field, submitting to the Book_Service should return
a validation error listing the missing fields.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "service.settings")

import django
django.setup()

from decimal import Decimal

from hypothesis import given, settings, HealthCheck
from hypothesis import strategies as st
from hypothesis.extra.django import TestCase as HypothesisTestCase
from rest_framework.test import APIClient


# ---------------------------------------------------------------------------
# Required fields and valid value strategies
# ---------------------------------------------------------------------------

REQUIRED_FIELDS = ["title", "author", "price", "stock"]

_ascii_lower = "abcdefghijklmnopqrstuvwxyz"
_digits = "0123456789"

FIELD_STRATEGIES = {
    "title": st.text(
        alphabet=_ascii_lower + _digits + " ", min_size=1, max_size=100
    ).map(lambda s: s.strip()).filter(lambda s: len(s) > 0),
    "author": st.text(
        alphabet=_ascii_lower + _digits + " ", min_size=1, max_size=100
    ).map(lambda s: s.strip()).filter(lambda s: len(s) > 0),
    "price": st.decimals(
        min_value=Decimal("0.01"),
        max_value=Decimal("9999.99"),
        places=2,
        allow_nan=False,
        allow_infinity=False,
    ).map(str),
    "stock": st.integers(min_value=0, max_value=100000),
}


# Strategy: pick a random non-empty proper subset of REQUIRED_FIELDS to INCLUDE.
# At least one field must be excluded.
# We generate all 2^4 - 1 = 15 subsets, then filter to those with size < 4.
included_fields_strategy = st.sampled_from(REQUIRED_FIELDS).flatmap(
    lambda _: st.frozensets(st.sampled_from(REQUIRED_FIELDS), min_size=0, max_size=3)
).filter(lambda s: len(s) < len(REQUIRED_FIELDS))


@st.composite
def incomplete_book_data(draw):
    """Generate a payload with a random subset of required fields included
    (at least one missing) and valid values for the included fields."""
    included = draw(
        st.frozensets(st.sampled_from(REQUIRED_FIELDS), min_size=0, max_size=3)
    )
    # Ensure at least one field is missing
    assert len(included) < len(REQUIRED_FIELDS)

    payload = {}
    for field in included:
        payload[field] = draw(FIELD_STRATEGIES[field])

    missing = set(REQUIRED_FIELDS) - included
    return payload, missing


# ---------------------------------------------------------------------------
# Test
# ---------------------------------------------------------------------------

class TestBookValidationRejectsIncompleteData(HypothesisTestCase):
    """Property 5 – Book validation rejects incomplete data."""

    def setUp(self):
        super().setUp()
        self.api_client = APIClient()

    @settings(max_examples=100, suppress_health_check=[HealthCheck.too_slow])
    @given(data=incomplete_book_data())
    def test_incomplete_book_rejected_with_missing_fields(self, data):
        """
        Submitting a book with at least one required field missing should
        return 400 with error keys for every missing field.
        """
        payload, missing_fields = data

        resp = self.api_client.post("/books/", payload, format="json")

        # Must be rejected
        self.assertEqual(resp.status_code, 400, f"Expected 400 but got {resp.status_code} for payload {payload}")

        # The error response must contain a key for each missing field
        for field in missing_fields:
            self.assertIn(
                field,
                resp.data,
                f"Missing field '{field}' not reported in error response: {resp.data}",
            )
