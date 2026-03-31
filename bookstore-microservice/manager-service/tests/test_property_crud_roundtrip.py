# Feature: bookstore-microservice, Property 6: Staff and Manager CRUD round-trip
"""
Property-based test for Manager_Service full CRUD round-trip.

**Validates: Requirements 3.1, 3.2, 3.3**

Property 6: For any valid manager data (name, unique email, role), the full CRUD
cycle (create, read, update, delete) on the Manager_Service should persist and
return correct data at each step, and the record should not be found after deletion.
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

names = st.text(
    alphabet=_ascii_lower + _digits + " ",
    min_size=1,
    max_size=100,
).map(lambda s: s.strip()).filter(lambda s: len(s) > 0)

roles = st.sampled_from(["admin", "editor", "viewer", "support", "analyst"])

email_locals = st.text(
    alphabet=_ascii_lower + _digits,
    min_size=1,
    max_size=20,
).filter(lambda s: s[0].isalpha())

email_domains = st.sampled_from(["example.com", "test.org", "mail.net", "demo.io"])


# ---------------------------------------------------------------------------
# Test
# ---------------------------------------------------------------------------

class TestManagerCrudRoundTrip(HypothesisTestCase):
    """Property 6 – Manager CRUD round-trip."""

    _uid = 0

    def setUp(self):
        super().setUp()
        self.api_client = APIClient()

    @settings(max_examples=100, suppress_health_check=[HealthCheck.too_slow])
    @given(
        name=names,
        role=roles,
        local=email_locals,
        domain=email_domains,
        updated_name=names,
        updated_role=roles,
        updated_local=email_locals,
        updated_domain=email_domains,
    )
    def test_manager_crud_round_trip(
        self, name, role, local, domain,
        updated_name, updated_role, updated_local, updated_domain,
    ):
        """
        Full CRUD cycle: CREATE -> READ -> UPDATE -> READ -> DELETE -> READ (404).
        """
        TestManagerCrudRoundTrip._uid += 1
        uid = TestManagerCrudRoundTrip._uid
        email = f"{local}{uid}@{domain}"
        updated_email = f"{updated_local}{uid}u@{updated_domain}"

        # 1. CREATE via POST – verify 201 and data matches
        resp = self.api_client.post(
            "/managers/",
            {"name": name, "email": email, "role": role},
            format="json",
        )
        self.assertEqual(resp.status_code, 201, resp.data)
        manager_id = resp.data["id"]
        self.assertEqual(resp.data["name"], name)
        self.assertEqual(resp.data["email"], email)
        self.assertEqual(resp.data["role"], role)

        # 2. READ via GET by id – verify data matches
        resp = self.api_client.get(f"/managers/{manager_id}/")
        self.assertEqual(resp.status_code, 200, resp.data)
        self.assertEqual(resp.data["name"], name)
        self.assertEqual(resp.data["email"], email)
        self.assertEqual(resp.data["role"], role)

        # 3. UPDATE via PUT with new data – verify 200 and data updated
        resp = self.api_client.put(
            f"/managers/{manager_id}/",
            {"name": updated_name, "email": updated_email, "role": updated_role},
            format="json",
        )
        self.assertEqual(resp.status_code, 200, resp.data)
        self.assertEqual(resp.data["name"], updated_name)
        self.assertEqual(resp.data["email"], updated_email)
        self.assertEqual(resp.data["role"], updated_role)

        # 4. READ again via GET – verify updated data
        resp = self.api_client.get(f"/managers/{manager_id}/")
        self.assertEqual(resp.status_code, 200, resp.data)
        self.assertEqual(resp.data["name"], updated_name)
        self.assertEqual(resp.data["email"], updated_email)
        self.assertEqual(resp.data["role"], updated_role)

        # 5. DELETE via DELETE – verify 204
        resp = self.api_client.delete(f"/managers/{manager_id}/")
        self.assertEqual(resp.status_code, 204)

        # 6. READ again via GET – verify 404
        resp = self.api_client.get(f"/managers/{manager_id}/")
        self.assertEqual(resp.status_code, 404)
