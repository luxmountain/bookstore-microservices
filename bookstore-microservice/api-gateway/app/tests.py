"""
Unit tests for API Gateway routing, proxy views, book_list, and view_cart.
"""
import json
from unittest.mock import patch, MagicMock

from django.test import TestCase, RequestFactory

from app.views import ApiProxyView, book_list, view_cart, SERVICE_ROUTES
from app.resilience import ServiceUnavailableError


class MockResponse:
    """Minimal mock for requests.Response."""

    def __init__(self, json_data=None, status_code=200, content=None, content_type='application/json'):
        self._json = json_data or {}
        self.status_code = status_code
        self.content = content or json.dumps(self._json).encode()
        self.headers = {'Content-Type': content_type}

    def json(self):
        return self._json


class BookListViewTests(TestCase):

    def setUp(self):
        self.factory = RequestFactory()

    @patch('app.views.resilient_request')
    def test_book_list_renders_books(self, mock_req):
        books = [{'id': 1, 'title': 'Test Book', 'author': 'Author', 'price': '9.99', 'stock': 5}]
        mock_req.return_value = MockResponse(json_data=books)

        request = self.factory.get('/books/')
        response = book_list(request)

        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Test Book', response.content)
        mock_req.assert_called_once_with('get', 'http://book-service:8002/books/')

    @patch('app.views.resilient_request')
    def test_book_list_empty(self, mock_req):
        mock_req.return_value = MockResponse(json_data=[])

        request = self.factory.get('/books/')
        response = book_list(request)

        self.assertEqual(response.status_code, 200)
        self.assertIn(b'No books available', response.content)

    @patch('app.views.resilient_request')
    def test_book_list_service_unavailable(self, mock_req):
        mock_req.side_effect = ServiceUnavailableError('Book service down')

        request = self.factory.get('/books/')
        response = book_list(request)

        self.assertEqual(response.status_code, 503)
        self.assertIn(b'Book Service is currently unavailable', response.content)


class ViewCartTests(TestCase):

    def setUp(self):
        self.factory = RequestFactory()

    @patch('app.views.resilient_request')
    def test_view_cart_renders_items(self, mock_req):
        cart_data = {'customer_id': 1, 'items': [{'id': 1, 'book_id': 10, 'quantity': 2}]}
        mock_req.return_value = MockResponse(json_data=cart_data)

        request = self.factory.get('/cart/1/')
        response = view_cart(request, customer_id=1)

        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Customer 1', response.content)
        mock_req.assert_called_once_with('get', 'http://cart-service:8003/carts/1/')

    @patch('app.views.resilient_request')
    def test_view_cart_empty(self, mock_req):
        cart_data = {'customer_id': 1, 'items': []}
        mock_req.return_value = MockResponse(json_data=cart_data)

        request = self.factory.get('/cart/1/')
        response = view_cart(request, customer_id=1)

        self.assertEqual(response.status_code, 200)
        self.assertIn(b'cart is empty', response.content)

    @patch('app.views.resilient_request')
    def test_view_cart_service_unavailable(self, mock_req):
        mock_req.side_effect = ServiceUnavailableError('Cart service down')

        request = self.factory.get('/cart/1/')
        response = view_cart(request, customer_id=1)

        self.assertEqual(response.status_code, 503)
        self.assertIn(b'Cart Service is currently unavailable', response.content)


class ApiProxyViewTests(TestCase):

    def setUp(self):
        self.factory = RequestFactory()

    @patch('app.views.resilient_request')
    def test_proxy_get_books(self, mock_req):
        mock_req.return_value = MockResponse(json_data=[{'id': 1}], status_code=200)

        request = self.factory.get('/api/books/')
        response = ApiProxyView.as_view()(request, path='books/')

        self.assertEqual(response.status_code, 200)
        mock_req.assert_called_once()
        call_args = mock_req.call_args
        self.assertEqual(call_args[0][0], 'get')
        self.assertIn('http://book-service:8002/books/', call_args[0][1])

    @patch('app.views.resilient_request')
    def test_proxy_post_customers(self, mock_req):
        mock_req.return_value = MockResponse(json_data={'id': 1}, status_code=201)

        body = json.dumps({'name': 'Test', 'email': 'test@example.com'})
        request = self.factory.post('/api/customers/', data=body, content_type='application/json')
        response = ApiProxyView.as_view()(request, path='customers/')

        self.assertEqual(response.status_code, 201)
        call_args = mock_req.call_args
        self.assertEqual(call_args[0][0], 'post')
        self.assertIn('http://customer-service:8001/customers/', call_args[0][1])

    @patch('app.views.resilient_request')
    def test_proxy_unknown_prefix_returns_404(self, mock_req):
        request = self.factory.get('/api/unknown/')
        response = ApiProxyView.as_view()(request, path='unknown/')

        self.assertEqual(response.status_code, 404)
        mock_req.assert_not_called()

    @patch('app.views.resilient_request')
    def test_proxy_service_unavailable_returns_error_page(self, mock_req):
        mock_req.side_effect = ServiceUnavailableError('Service down')

        request = self.factory.get('/api/books/')
        response = ApiProxyView.as_view()(request, path='books/')

        self.assertEqual(response.status_code, 503)
        self.assertIn(b'backend service is currently unavailable', response.content)

    def test_service_routes_has_all_prefixes(self):
        expected = {'customers', 'staff', 'managers', 'catalogs', 'books',
                    'carts', 'cart-items', 'orders', 'payments', 'shipments',
                    'reviews', 'recommendations'}
        self.assertEqual(set(SERVICE_ROUTES.keys()), expected)

    @patch('app.views.resilient_request')
    def test_proxy_forwards_query_string(self, mock_req):
        mock_req.return_value = MockResponse(json_data=[], status_code=200)

        request = self.factory.get('/api/reviews/?book_id=5')
        response = ApiProxyView.as_view()(request, path='reviews/')

        call_url = mock_req.call_args[0][1]
        self.assertIn('book_id=5', call_url)
