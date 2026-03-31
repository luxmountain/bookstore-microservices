# Feature: bookstore-microservice, Property 11: Order creation triggers payment and shipping
"""
Property-based test for Order_Service order creation triggers payment and shipping.

**Validates: Requirements 6.2, 6.3**

Property 11: For any created order, the Order_Service should send a REST
request to the Pay_Service with the order_id and amount, and a REST request
to the Ship_Service with the order_id and shipping_method.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "service.settings")

import django
django.setup()

from unittest.mock import patch, MagicMock, call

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

def _mock_resilient_request(*args, **kwargs):
    """Route mocked resilient_request calls to appropriate mock responses."""
    url = args[1] if len(args) > 1 else kwargs.get("url", "")
    resp = MagicMock()
    resp.raise_for_status = MagicMock()
    if "/payments/" in url:
        resp.status_code = 201
        resp.json.return_value = {"id": 1, "order_id": 1, "amount": "10.00", "status": "Pending"}
    elif "/shipments/" in url:
        resp.status_code = 201
        resp.json.return_value = {"id": 1, "order_id": 1, "shipping_method": "standard", "status": "Pending"}
    else:
        resp.status_code = 200
    return resp


# ---------------------------------------------------------------------------
# Test
# ---------------------------------------------------------------------------

class TestOrderTriggersPaymentAndShipping(HypothesisTestCase):
    """Property 11 – Order creation triggers payment and shipping."""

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
    def test_order_creation_triggers_payment_and_shipping(
        self, customer_id, payment_method, shipping_method, total_amount
    ):
        """
        Create an order with random valid data and verify that
        resilient_request is called once for Pay_Service (POST /payments/)
        with order_id and amount, and once for Ship_Service
        (POST /shipments/) with order_id and shipping_method.
        """
        with patch("app.views.resilient_request", side_effect=_mock_resilient_request) as mock_req:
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

        order_id = resp.data["id"]

        # Collect the calls made to resilient_request
        self.assertEqual(mock_req.call_count, 2, "Expected exactly 2 resilient_request calls (payment + shipping)")

        pay_call = mock_req.call_args_list[0]
        ship_call = mock_req.call_args_list[1]

        # --- Verify Pay_Service call ---
        # positional args: ('POST', '<PAY_SERVICE_URL>/payments/')
        self.assertEqual(pay_call[0][0], "POST")
        self.assertIn("/payments/", pay_call[0][1])

        pay_json = pay_call[1]["json"]
        self.assertEqual(pay_json["order_id"], order_id)
        self.assertEqual(pay_json["amount"], str(total_amount))

        # --- Verify Ship_Service call ---
        # positional args: ('POST', '<SHIP_SERVICE_URL>/shipments/')
        self.assertEqual(ship_call[0][0], "POST")
        self.assertIn("/shipments/", ship_call[0][1])

        ship_json = ship_call[1]["json"]
        self.assertEqual(ship_json["order_id"], order_id)
        self.assertEqual(ship_json["shipping_method"], shipping_method)
