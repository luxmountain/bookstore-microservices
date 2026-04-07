import json

from django.http import HttpResponse, JsonResponse
from django.shortcuts import render
from django.views import View

from .resilience import resilient_request, ServiceUnavailableError


# Service URL routing map for /api/* proxy
SERVICE_ROUTES = {
    'customers': 'http://customer-service:8000',
    'staff': 'http://staff-service:8000',
    'managers': 'http://manager-service:8000',
    'catalogs': 'http://catalog-service:8000',
    'books': 'http://book-service:8000',
    'carts': 'http://cart-service:8000',
    'cart-items': 'http://cart-service:8000',
    'orders': 'http://order-service:8000',
    'payments': 'http://pay-service:8000',
    'shipments': 'http://ship-service:8000',
    'reviews': 'http://comment-rate-service:8000',
    'recommendations': 'http://recommender-ai-service:8000',
}

BOOK_SERVICE_URL = 'http://book-service:8000'
CART_SERVICE_URL = 'http://cart-service:8000'


class ApiProxyView(View):
    """Proxy view that routes /api/* requests to the correct backend service."""

    def dispatch(self, request, *args, **kwargs):
        path = kwargs.get('path', '')
        prefix = path.split('/')[0] if path else ''

        base_url = SERVICE_ROUTES.get(prefix)
        if not base_url:
            return JsonResponse({'error': f'Unknown service prefix: {prefix}'}, status=404)

        backend_url = f'{base_url}/{path}'
        if request.META.get('QUERY_STRING'):
            backend_url += f'?{request.META["QUERY_STRING"]}'

        method = request.method.lower()

        # Forward headers (content-type)
        headers = {}
        content_type = request.content_type
        if content_type:
            headers['Content-Type'] = content_type

        # Forward body for methods that have one
        kwargs_req = {'headers': headers}
        if method in ('post', 'put', 'patch'):
            kwargs_req['data'] = request.body

        try:
            response = resilient_request(method, backend_url, **kwargs_req)
            django_response = HttpResponse(
                content=response.content,
                status=response.status_code,
                content_type=response.headers.get('Content-Type', 'application/json'),
            )
            return django_response
        except ServiceUnavailableError:
            return render(request, 'error.html', {
                'message': 'The backend service is currently unavailable. Please try again later.',
            }, status=503)


def book_list(request):
    """GET /books/ - Fetch books from Book_Service and render books.html."""
    try:
        response = resilient_request('get', f'{BOOK_SERVICE_URL}/books/')
        books = response.json()
    except ServiceUnavailableError:
        return render(request, 'error.html', {
            'message': 'The Book Service is currently unavailable. Please try again later.',
        }, status=503)
    return render(request, 'books.html', {'books': books})


def view_cart(request, customer_id):
    """GET /cart/{customer_id}/ - Fetch cart from Cart_Service and render cart.html."""
    try:
        response = resilient_request('get', f'{CART_SERVICE_URL}/carts/{customer_id}/')
        cart = response.json()
    except ServiceUnavailableError:
        return render(request, 'error.html', {
            'message': 'The Cart Service is currently unavailable. Please try again later.',
        }, status=503)
    return render(request, 'cart.html', {'cart': cart, 'customer_id': customer_id})
