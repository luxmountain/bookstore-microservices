from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

from .models import Review
from .serializers import ReviewSerializer


class ReviewListCreate(APIView):
    """POST: create a review. GET: list reviews, optionally filtered by book_id."""

    def get(self, request):
        book_id = request.query_params.get('book_id')
        if book_id is not None:
            reviews = Review.objects.filter(book_id=book_id)
        else:
            reviews = Review.objects.all()
        serializer = ReviewSerializer(reviews, many=True)
        return Response(serializer.data)

    def post(self, request):
        serializer = ReviewSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
