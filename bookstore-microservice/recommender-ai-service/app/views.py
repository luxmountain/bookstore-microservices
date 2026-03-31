from rest_framework.views import APIView
from rest_framework.response import Response

from .models import Recommendation

DEFAULT_BOOK_IDS = [1, 2, 3, 4, 5]


class RecommendationDetail(APIView):
    """GET /recommendations/{customer_id}/ - return recommended book_ids for a customer."""

    def get(self, request, customer_id):
        recommendation = (
            Recommendation.objects.filter(customer_id=customer_id)
            .order_by('-generated_at')
            .first()
        )
        if recommendation:
            book_ids = recommendation.book_ids
        else:
            book_ids = DEFAULT_BOOK_IDS

        return Response({
            'customer_id': customer_id,
            'book_ids': book_ids,
        })
