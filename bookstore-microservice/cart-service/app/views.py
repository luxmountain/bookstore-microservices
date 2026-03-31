import os

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

from .models import Cart, CartItem
from .serializers import CartSerializer, CartItemSerializer
from .resilience import resilient_request, ServiceUnavailableError

BOOK_SERVICE_URL = os.environ.get('BOOK_SERVICE_URL', 'http://book-service:8002')


class CartCreate(APIView):
    """POST /carts/ — create a cart for a customer."""

    def post(self, request):
        serializer = CartSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class ViewCart(APIView):
    """GET /carts/{customer_id}/ — return cart with all items for a customer."""

    def get(self, request, customer_id):
        try:
            cart = Cart.objects.get(customer_id=customer_id)
        except Cart.DoesNotExist:
            return Response(
                {'detail': 'Not found.'}, status=status.HTTP_404_NOT_FOUND
            )
        serializer = CartSerializer(cart)
        return Response(serializer.data)


class AddCartItem(APIView):
    """POST /cart-items/ — add item to cart after validating book exists."""

    def post(self, request):
        book_id = request.data.get('book_id')

        # Validate book exists via Book_Service
        try:
            resp = resilient_request(
                'GET',
                f"{BOOK_SERVICE_URL}/books/{book_id}/",
            )
            if resp.status_code == 404:
                return Response(
                    {'error': 'Book not found.'},
                    status=status.HTTP_400_BAD_REQUEST,
                )
        except ServiceUnavailableError:
            return Response(
                {'error': 'Book service unavailable.'},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        serializer = CartItemSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class CartItemDetail(APIView):
    """PUT and DELETE /cart-items/{id}/ — update or remove a cart item."""

    def _get_item(self, pk):
        try:
            return CartItem.objects.get(pk=pk)
        except CartItem.DoesNotExist:
            return None

    def put(self, request, pk):
        item = self._get_item(pk)
        if item is None:
            return Response(
                {'detail': 'Not found.'}, status=status.HTTP_404_NOT_FOUND
            )
        serializer = CartItemSerializer(item, data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        item = self._get_item(pk)
        if item is None:
            return Response(
                {'detail': 'Not found.'}, status=status.HTTP_404_NOT_FOUND
            )
        item.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
