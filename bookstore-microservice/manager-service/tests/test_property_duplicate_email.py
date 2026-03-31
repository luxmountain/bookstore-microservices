# Feature: bookstore-microservice, Property 3: Duplicate email rejection
"""
Property-based test for duplicate email rejection in Manager_Service.

**Validates: Requirements 1.5, 3.4**

Property 3: For Manager_Service, if a record with a given email already exists,
attempting to create another record with the same email should return a validation
error and not create a duplicate.
"""

import os
import sys

# Ensure the manager-service root is on the path and Django is configured
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "service.settings")

import django
django.setup()

from hypothesis import given, settings, HealthCheck
from hypothesis import strategies as st
from hypothesis.extra.django import TestCase as HypothesisTestCase
from rest_framework.test import APIClient

from app.models import Manager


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

roles = st.sampled_from(["admin", "director", "supervisor", "lead", "coordinator"])

email_locals = st.text(
    alphabet=_ascii_lower + _digits,
    min_size=1,
    max_size=20,
).filter(lambda s: s[0].isalpha())

email_domains = st.sampled_from(["example.com", "test.org", "mail.net", "demo.io"])


# ---------------------------------------------------------------------------
# Test
# ---------------------------------------------------------------------------

class TestManagerDuplicateEmailRejection(HypothesisTestCase):
    """Property 3 – duplicate email rejection for Manager_Service."""

    _uid = 0

    def setUp(self):
        super().setUp()
        self.api_client = APIClient()

    @settings(max_examples=100, suppress_health_check=[HealthCheck.too_slow])
    @given(
        name1=names,
        name2=names,
        role1=roles,
        role2=roles,
        local=email_locals,
        domain=email_domains,
    )
    def test_duplicate_email_rejected(self, name1, name2, role1, role2, local, domain):
        """
        Create a manager, then attempt to create another with the same email.
        The second attempt should fail with 400 and mention email uniqueness.
        Only one record should exist with that email.
        """
        TestManagerDuplicateEmailRejection._uid += 1
        email = f"{local}{TestManagerDuplicateEmailRejection._uid}@{domain}"

        # --- First creation should succeed ---
        resp1 = self.api_client.post(
            "/managers/",
            {"name": name1, "email": email, "role": role1},
            format="json",
        )
        self.assertEqual(resp1.status_code, 201, resp1.data)

        # --- Second creation with same email should fail ---
        resp2 = self.api_client.post(
            "/managers/",
            {"name": name2, "email": email, "role": role2},
            format="json",
        )
        self.assertEqual(resp2.status_code, 400, resp2.data)

        # Verify error response mentions email
        self.assertIn("email", resp2.data)

        # Verify only one record exists with that email
        count = Manager.objects.filter(email=email).count()
        self.assertEqual(count, 1)
