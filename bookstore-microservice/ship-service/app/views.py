from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

from .models import Shipment
from .serializers import ShipmentSerializer


class ShipmentListCreate(APIView):
    """POST: create a shipment."""

    def post(self, request):
        serializer = ShipmentSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class ShipmentDetail(APIView):
    """GET a single shipment by id."""

    def get(self, request, pk):
        try:
            shipment = Shipment.objects.get(pk=pk)
        except Shipment.DoesNotExist:
            return Response(
                {'detail': 'Not found.'}, status=status.HTTP_404_NOT_FOUND
            )
        serializer = ShipmentSerializer(shipment)
        return Response(serializer.data)
