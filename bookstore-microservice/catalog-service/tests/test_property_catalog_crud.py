# Feature: bookstore-microservice, Property 7: Catalog CRUD round-trip
"""
Property-based test for Catalog_Service full CRUD round-trip.

**Validates: Requirements 4.1, 4.2, 4.3**

Property 7: For any valid catalog data (name, description), the full CRUD
cycle on the Catalog_Service should persist and return correct data at each
step, listing all catalogs should include every created catalog, and the
record should not be found after deletion.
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

catalog_names = st.text(
    alphabet=_ascii_lower + _digits + " ",
    min_size=1,
    max_size=100,
).map(lambda s: s.strip()).filter(lambda s: len(s) > 0)

catalog_descriptions = st.text(
    alphabet=_ascii_lower + _digits + " .,!",
    min_size=0,
    max_size=200,
).map(lambda s: s.strip())


# ---------------------------------------------------------------------------
# Test
# ---------------------------------------------------------------------------

class TestCatalogCrudRoundTrip(HypothesisTestCase):
    """Property 7 – Catalog CRUD round-trip."""

    def setUp(self):
        super().setUp()
        self.api_client = APIClient()

    @settings(max_examples=100, suppress_health_check=[HealthCheck.too_slow])
    @given(
        name=catalog_names,
        description=catalog_descriptions,
        updated_name=catalog_names,
        updated_description=catalog_descriptions,
    )
    def test_catalog_crud_round_trip(
        self, name, description, updated_name, updated_description,
    ):
        """
        Full CRUD cycle:
        CREATE -> READ -> UPDATE -> READ -> LIST (includes created) -> DELETE -> READ (404).
        """
        # 1. CREATE via POST /catalogs/ – verify 201
        resp = self.api_client.post(
            "/catalogs/",
            {"name": name, "description": description},
            format="json",
        )
        self.assertEqual(resp.status_code, 201, resp.data)
        catalog_id = resp.data["id"]
        self.assertEqual(resp.data["name"], name)
        self.assertEqual(resp.data["description"], description)

        # 2. READ via GET /catalogs/{id}/ – verify data matches
        resp = self.api_client.get(f"/catalogs/{catalog_id}/")
        self.assertEqual(resp.status_code, 200, resp.data)
        self.assertEqual(resp.data["name"], name)
        self.assertEqual(resp.data["description"], description)

        # 3. UPDATE via PUT /catalogs/{id}/ – verify 200
        resp = self.api_client.put(
            f"/catalogs/{catalog_id}/",
            {"name": updated_name, "description": updated_description},
            format="json",
        )
        self.assertEqual(resp.status_code, 200, resp.data)
        self.assertEqual(resp.data["name"], updated_name)
        self.assertEqual(resp.data["description"], updated_description)

        # 4. READ again – verify updated data
        resp = self.api_client.get(f"/catalogs/{catalog_id}/")
        self.assertEqual(resp.status_code, 200, resp.data)
        self.assertEqual(resp.data["name"], updated_name)
        self.assertEqual(resp.data["description"], updated_description)

        # 5. LIST all via GET /catalogs/ – verify created catalog is present
        resp = self.api_client.get("/catalogs/")
        self.assertEqual(resp.status_code, 200)
        catalog_ids = [c["id"] for c in resp.data]
        self.assertIn(catalog_id, catalog_ids)

        # 6. DELETE via DELETE /catalogs/{id}/ – verify 204
        resp = self.api_client.delete(f"/catalogs/{catalog_id}/")
        self.assertEqual(resp.status_code, 204)

        # 7. READ again – verify 404
        resp = self.api_client.get(f"/catalogs/{catalog_id}/")
        self.assertEqual(resp.status_code, 404)
