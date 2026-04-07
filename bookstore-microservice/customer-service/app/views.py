import datetime
import logging
import os

import jwt
from django.conf import settings
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

from .models import Customer
from .serializers import CustomerSerializer
from .resilience import resilient_request, ServiceUnavailableError

logger = logging.getLogger(__name__)

CART_SERVICE_URL = os.environ.get('CART_SERVICE_URL', 'http://cart-service:8003')


def _make_token(user):
    payload = {
        'user_id': user.id,
        'email': user.email,
        'exp': datetime.datetime.utcnow() + datetime.timedelta(days=7),
    }
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm='HS256')


class CustomerLogin(APIView):
    """POST: login by email, return user info + JWT token."""

    def post(self, request):
        email = request.data.get('email')
        if not email:
            return Response({'detail': 'Email is required.'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            customer = Customer.objects.get(email=email)
        except Customer.DoesNotExist:
            return Response({'detail': 'Customer not found.'}, status=status.HTTP_404_NOT_FOUND)
        data = CustomerSerializer(customer).data
        data['token'] = _make_token(customer)
        return Response(data)


class CustomerListCreate(APIView):
    """GET: list all customers. POST: create customer and trigger cart creation."""

    def get(self, request):
        customers = Customer.objects.all()
        serializer = CustomerSerializer(customers, many=True)
        return Response(serializer.data)

    def post(self, request):
        serializer = CustomerSerializer(data=request.data)
        if serializer.is_valid():
            customer = serializer.save()

            # Trigger cart creation in Cart_Service
            try:
                resilient_request(
                    'POST',
                    CART_SERVICE_URL + '/carts/',
                    json={'customer_id': customer.id},
                )
            except (ServiceUnavailableError, Exception) as exc:
                logger.error(
                    "Failed to create cart for customer %s: %s",
                    customer.id,
                    exc,
                )

            data = CustomerSerializer(customer).data
            data['token'] = _make_token(customer)
            return Response(data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class CustomerDetail(APIView):
    """GET, PUT, DELETE a single customer by id."""

    def _get_customer(self, pk):
        try:
            return Customer.objects.get(pk=pk)
        except Customer.DoesNotExist:
            return None

    def get(self, request, pk):
        customer = self._get_customer(pk)
        if customer is None:
            return Response(
                {'detail': 'Not found.'}, status=status.HTTP_404_NOT_FOUND
            )
        serializer = CustomerSerializer(customer)
        return Response(serializer.data)

    def put(self, request, pk):
        customer = self._get_customer(pk)
        if customer is None:
            return Response(
                {'detail': 'Not found.'}, status=status.HTTP_404_NOT_FOUND
            )
        serializer = CustomerSerializer(customer, data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        customer = self._get_customer(pk)
        if customer is None:
            return Response(
                {'detail': 'Not found.'}, status=status.HTTP_404_NOT_FOUND
            )
        customer.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
