"""
Unit tests for JWT authentication middleware.
"""
import time

import jwt
from django.test import TestCase, RequestFactory
from django.conf import settings

from app.middleware import JWTAuthenticationMiddleware, _is_public_path


JWT_SECRET = settings.JWT_SECRET_KEY


def _make_token(payload, secret=JWT_SECRET, algorithm='HS256'):
    """Helper to create a JWT token."""
    return jwt.encode(payload, secret, algorithm=algorithm)


def _dummy_response(request):
    """Dummy get_response callable that returns a 200 with user_identity info."""
    from django.http import JsonResponse
    identity = getattr(request, 'user_identity', None)
    return JsonResponse({'ok': True, 'user_identity': identity}, status=200)


class PublicPathTests(TestCase):

    def test_books_path_is_public(self):
        self.assertTrue(_is_public_path('/books/'))

    def test_cart_path_is_public(self):
        self.assertTrue(_is_public_path('/cart/1/'))

    def test_api_path_is_not_public(self):
        self.assertFalse(_is_public_path('/api/books/'))


class JWTMiddlewareTests(TestCase):

    def setUp(self):
        self.factory = RequestFactory()
        self.middleware = JWTAuthenticationMiddleware(_dummy_response)

    def test_public_path_skips_auth(self):
        request = self.factory.get('/books/')
        response = self.middleware(request)
        self.assertEqual(response.status_code, 200)

    def test_missing_auth_header_returns_401(self):
        request = self.factory.get('/api/books/')
        response = self.middleware(request)
        self.assertEqual(response.status_code, 401)

    def test_non_bearer_auth_header_returns_401(self):
        request = self.factory.get('/api/books/', HTTP_AUTHORIZATION='Basic abc123')
        response = self.middleware(request)
        self.assertEqual(response.status_code, 401)

    def test_invalid_token_returns_401(self):
        request = self.factory.get('/api/books/', HTTP_AUTHORIZATION='Bearer not.a.valid.token')
        response = self.middleware(request)
        self.assertEqual(response.status_code, 401)

    def test_expired_token_returns_401(self):
        payload = {'user_id': 1, 'email': 'a@b.com', 'exp': int(time.time()) - 10}
        token = _make_token(payload)
        request = self.factory.get('/api/books/', HTTP_AUTHORIZATION=f'Bearer {token}')
        response = self.middleware(request)
        self.assertEqual(response.status_code, 401)

    def test_valid_token_attaches_identity_and_forwards(self):
        payload = {'user_id': 42, 'email': 'user@example.com', 'exp': int(time.time()) + 300}
        token = _make_token(payload)
        request = self.factory.get('/api/books/', HTTP_AUTHORIZATION=f'Bearer {token}')
        response = self.middleware(request)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(request.user_identity['user_id'], 42)
        self.assertEqual(request.user_identity['email'], 'user@example.com')

    def test_wrong_secret_returns_401(self):
        payload = {'user_id': 1, 'email': 'a@b.com', 'exp': int(time.time()) + 300}
        token = _make_token(payload, secret='wrong-secret')
        request = self.factory.get('/api/books/', HTTP_AUTHORIZATION=f'Bearer {token}')
        response = self.middleware(request)
        self.assertEqual(response.status_code, 401)
