import os

import requests as http_requests
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

from .models import Cart, CartItem
from .serializers import CartSerializer, CartItemSerializer, CartItemWriteSerializer
from .resilience import resilient_request, ServiceUnavailableError

BOOK_SERVICE_URL = os.environ.get('BOOK_SERVICE_URL', 'http://book-service:8002')


def _enrich_items(items_data):
    """Attach book details to each cart item."""
    book_ids = {item['book_id'] for item in items_data}
    books = {}
    for bid in book_ids:
        try:
            resp = http_requests.get(f"{BOOK_SERVICE_URL}/books/{bid}/", timeout=5)
            if resp.status_code == 200:
                books[bid] = resp.json()
        except Exception:
            pass
    for item in items_data:
        item['book'] = books.get(item['book_id'])
    return items_data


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
        data = CartSerializer(cart).data
        data['items'] = _enrich_items(data.get('items', []))
        return Response(data)


class AddCartItem(APIView):
    """POST /cart-items/ — add item to cart after validating book exists."""

    def post(self, request):
        book_id = request.data.get('book_id')

        # Validate book exists via Book_Service
        try:
            resp = http_requests.get(f"{BOOK_SERVICE_URL}/books/{book_id}/", timeout=5)
            if resp.status_code == 404:
                return Response(
                    {'error': 'Book not found.'},
                    status=status.HTTP_400_BAD_REQUEST,
                )
        except Exception:
            return Response(
                {'error': 'Book service unavailable.'},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        # Accept cart_id from frontend, map to cart FK
        write_data = request.data.copy() if hasattr(request.data, 'copy') else dict(request.data)
        if 'cart_id' in write_data and 'cart' not in write_data:
            write_data['cart'] = write_data.pop('cart_id')

        serializer = CartItemWriteSerializer(data=write_data)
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
        serializer = CartItemWriteSerializer(item, data=request.data, partial=True)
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
