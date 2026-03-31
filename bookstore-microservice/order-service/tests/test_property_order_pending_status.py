# Feature: bookstore-microservice, Property 10: Order creation sets Pending status
"""
Property-based test for Order_Service order creation sets Pending status.

**Validates: Requirements 6.1**

Property 10: For any valid order data (customer_id, payment_method,
shipping_method), creating an order should result in a record with
status "Pending".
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
payment_methods = st.sampled_from(["credit_card", "debit_card", "paypal", "bank_transfer", "cash"])
shipping_methods = st.sampled_from(["standard", "express", "overnight", "pickup"])
total_amounts = st.decimals(min_value=1, max_value=99999, places=2, allow_nan=False, allow_infinity=False)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _mock_pay_response():
    """Return a mock response simulating a successful Pay_Service call."""
    resp = MagicMock()
    resp.status_code = 201
    resp.json.return_value = {"id": 1, "order_id": 1, "amount": "10.00", "status": "Pending"}
    resp.raise_for_status = MagicMock()
    return resp


def _mock_ship_response():
    """Return a mock response simulating a successful Ship_Service call."""
    resp = MagicMock()
    resp.status_code = 201
    resp.json.return_value = {"id": 1, "order_id": 1, "shipping_method": "standard", "status": "Pending"}
    resp.raise_for_status = MagicMock()
    return resp


def _mock_resilient_request(*args, **kwargs):
    """Route mocked resilient_request calls to appropriate mock responses."""
    url = args[1] if len(args) > 1 else kwargs.get("url", "")
    if "/payments/" in url:
        return _mock_pay_response()
    if "/shipments/" in url:
        return _mock_ship_response()
    resp = MagicMock()
    resp.status_code = 200
    resp.raise_for_status = MagicMock()
    return resp


# ---------------------------------------------------------------------------
# Test
# ---------------------------------------------------------------------------

class TestOrderCreationSetsPendingStatus(HypothesisTestCase):
    """Property 10 – Order creation sets Pending status."""

    def setUp(self):
        super().setUp()
        self.api_client = APIClient()

    @settings(max_examples=100, suppress_health_check=[HealthCheck.too_slow])
    @given(
        customer_id=customer_ids,
        payment_method=payment_methods,
        shipping_method=shipping_methods,
        total_amount=total_amounts,
    )
    def test_order_creation_sets_pending_status(self, customer_id, payment_method, shipping_method, total_amount):
        """
        Create an order with random valid data (mocking Pay/Ship services)
        and verify the returned status is 'Pending'.
        """
        with patch("app.views.resilient_request", side_effect=_mock_resilient_request):
            resp = self.api_client.post(
                "/orders/",
                {
                    "customer_id": customer_id,
                    "payment_method": payment_method,
                    "shipping_method": shipping_method,
                    "total_amount": str(total_amount),
                },
                format="json",
            )

        self.assertEqual(resp.status_code, 201, resp.data)
        self.assertEqual(resp.data["status"], "Pending")
        self.assertEqual(resp.data["customer_id"], customer_id)
        self.assertEqual(resp.data["payment_method"], payment_method)
        self.assertEqual(resp.data["shipping_method"], shipping_method)
