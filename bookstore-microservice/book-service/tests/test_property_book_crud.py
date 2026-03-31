# Feature: bookstore-microservice, Property 4: Book CRUD round-trip
"""
Property-based test for Book_Service full CRUD round-trip.

**Validates: Requirements 2.1, 2.2, 2.3, 2.4**

Property 4: For any valid book data (title, author, price, stock), creating
a book, retrieving it, updating it with new values, retrieving again, and
then deleting it should: return the original data on first retrieval, return
the updated data on second retrieval, and result in the book not being found
after deletion.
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

_ascii_lower = "abcdefghijklmnopqrstuvwxyz"
_digits = "0123456789"

book_titles = st.text(
    alphabet=_ascii_lower + _digits + " ",
    min_size=1,
    max_size=100,
).map(lambda s: s.strip()).filter(lambda s: len(s) > 0)

book_authors = st.text(
    alphabet=_ascii_lower + _digits + " ",
    min_size=1,
    max_size=100,
).map(lambda s: s.strip()).filter(lambda s: len(s) > 0)

from decimal import Decimal

book_prices = st.decimals(
    min_value=Decimal("0.01"),
    max_value=Decimal("9999.99"),
    places=2,
    allow_nan=False,
    allow_infinity=False,
).map(str)

book_stocks = st.integers(min_value=0, max_value=100000)


# ---------------------------------------------------------------------------
# Test
# ---------------------------------------------------------------------------

class TestBookCrudRoundTrip(HypothesisTestCase):
    """Property 4 – Book CRUD round-trip."""

    def setUp(self):
        super().setUp()
        self.api_client = APIClient()

    @settings(max_examples=100, suppress_health_check=[HealthCheck.too_slow])
    @given(
        title=book_titles,
        author=book_authors,
        price=book_prices,
        stock=book_stocks,
        updated_title=book_titles,
        updated_author=book_authors,
        updated_price=book_prices,
        updated_stock=book_stocks,
    )
    def test_book_crud_round_trip(
        self, title, author, price, stock,
        updated_title, updated_author, updated_price, updated_stock,
    ):
        """
        Full CRUD cycle:
        CREATE -> READ -> UPDATE -> READ -> DELETE -> READ (404).
        """
        # 1. CREATE via POST /books/ – verify 201
        resp = self.api_client.post(
            "/books/",
            {"title": title, "author": author, "price": price, "stock": stock},
            format="json",
        )
        self.assertEqual(resp.status_code, 201, resp.data)
        book_id = resp.data["id"]
        self.assertEqual(resp.data["title"], title)
        self.assertEqual(resp.data["author"], author)
        self.assertEqual(str(resp.data["price"]), price)
        self.assertEqual(resp.data["stock"], stock)

        # 2. READ via GET /books/{id}/ – verify data matches
        resp = self.api_client.get(f"/books/{book_id}/")
        self.assertEqual(resp.status_code, 200, resp.data)
        self.assertEqual(resp.data["title"], title)
        self.assertEqual(resp.data["author"], author)
        self.assertEqual(str(resp.data["price"]), price)
        self.assertEqual(resp.data["stock"], stock)

        # 3. UPDATE via PUT /books/{id}/ – verify 200
        resp = self.api_client.put(
            f"/books/{book_id}/",
            {
                "title": updated_title,
                "author": updated_author,
                "price": updated_price,
                "stock": updated_stock,
            },
            format="json",
        )
        self.assertEqual(resp.status_code, 200, resp.data)
        self.assertEqual(resp.data["title"], updated_title)
        self.assertEqual(resp.data["author"], updated_author)
        self.assertEqual(str(resp.data["price"]), updated_price)
        self.assertEqual(resp.data["stock"], updated_stock)

        # 4. READ again – verify updated data
        resp = self.api_client.get(f"/books/{book_id}/")
        self.assertEqual(resp.status_code, 200, resp.data)
        self.assertEqual(resp.data["title"], updated_title)
        self.assertEqual(resp.data["author"], updated_author)
        self.assertEqual(str(resp.data["price"]), updated_price)
        self.assertEqual(resp.data["stock"], updated_stock)

        # 5. DELETE via DELETE /books/{id}/ – verify 204
        resp = self.api_client.delete(f"/books/{book_id}/")
        self.assertEqual(resp.status_code, 204)

        # 6. READ again – verify 404
        resp = self.api_client.get(f"/books/{book_id}/")
        self.assertEqual(resp.status_code, 404)
