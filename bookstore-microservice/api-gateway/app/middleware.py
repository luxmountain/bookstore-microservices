import jwt
from django.conf import settings
from django.http import JsonResponse


# Paths that do not require JWT authentication
PUBLIC_PATHS = [
    '/books/',
    '/cart/',
    '/api/books/',
    '/api/catalogs/',
    '/api/reviews/',
    '/api/customers/',
    '/api/customers/login/',
    '/api/staff/login/',
    '/api/managers/login/',
]


def _is_public_path(path):
    """Return True if the request path matches a public (exempt) path prefix."""
    for prefix in PUBLIC_PATHS:
        if path.startswith(prefix):
            return True
    return False


class JWTAuthenticationMiddleware:
    """
    Django middleware that validates JWT tokens on incoming requests.

    - Public paths (defined in PUBLIC_PATHS) are exempt from authentication.
    - For all other paths, the middleware checks the Authorization header for
      a Bearer token, decodes it using PyJWT, and attaches user identity to
      the request object.
    - Returns 401 Unauthorized for missing, invalid, or expired tokens.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if _is_public_path(request.path):
            return self.get_response(request)

        auth_header = request.META.get('HTTP_AUTHORIZATION', '')

        if not auth_header.startswith('Bearer '):
            return JsonResponse(
                {'detail': 'Authentication credentials were not provided.'},
                status=401,
            )

        token = auth_header[7:]  # Strip "Bearer " prefix

        try:
            payload = jwt.decode(
                token,
                settings.JWT_SECRET_KEY,
                algorithms=['HS256'],
            )
        except jwt.ExpiredSignatureError:
            return JsonResponse(
                {'detail': 'Token has expired.'},
                status=401,
            )
        except jwt.InvalidTokenError:
            return JsonResponse(
                {'detail': 'Invalid token.'},
                status=401,
            )

        # Attach decoded user identity to the request
        request.user_identity = {
            'user_id': payload.get('user_id'),
            'email': payload.get('email'),
        }

        return self.get_response(request)
