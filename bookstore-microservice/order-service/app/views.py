import logging
import os

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

from .models import Order
from .serializers import OrderSerializer
from .resilience import resilient_request, ServiceUnavailableError

logger = logging.getLogger(__name__)

PAY_SERVICE_URL = os.environ.get('PAY_SERVICE_URL', 'http://pay-service:8008')
SHIP_SERVICE_URL = os.environ.get('SHIP_SERVICE_URL', 'http://ship-service:8009')


class OrderListCreate(APIView):
    """GET: list all orders. POST: create order and trigger payment + shipping."""

    def get(self, request):
        orders = Order.objects.all()
        serializer = OrderSerializer(orders, many=True)
        return Response(serializer.data)

    def post(self, request):
        serializer = OrderSerializer(data=request.data)
        if serializer.is_valid():
            order = serializer.save()

            # Call Pay_Service
            try:
                pay_resp = resilient_request(
                    'POST',
                    PAY_SERVICE_URL + '/payments/',
                    json={'order_id': order.id, 'amount': str(order.total_amount)},
                )
                if not (200 <= pay_resp.status_code < 300):
                    order.status = 'Failed'
                    order.save()
                    return Response(
                        OrderSerializer(order).data,
                        status=status.HTTP_201_CREATED,
                    )
            except (ServiceUnavailableError, Exception) as exc:
                logger.error("Pay_Service unreachable for order %s: %s", order.id, exc)
                order.status = 'Failed'
                order.save()
                return Response(
                    OrderSerializer(order).data,
                    status=status.HTTP_201_CREATED,
                )

            # Call Ship_Service
            try:
                ship_resp = resilient_request(
                    'POST',
                    SHIP_SERVICE_URL + '/shipments/',
                    json={'order_id': order.id, 'shipping_method': order.shipping_method},
                )
                if not (200 <= ship_resp.status_code < 300):
                    order.status = 'Failed'
                    order.save()
            except (ServiceUnavailableError, Exception) as exc:
                logger.error("Ship_Service unreachable for order %s: %s", order.id, exc)
                order.status = 'Failed'
                order.save()

            return Response(
                OrderSerializer(order).data,
                status=status.HTTP_201_CREATED,
            )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class OrderDetail(APIView):
    """GET a single order by id."""

    def get(self, request, pk):
        try:
            order = Order.objects.get(pk=pk)
        except Order.DoesNotExist:
            return Response(
                {'detail': 'Not found.'}, status=status.HTTP_404_NOT_FOUND
            )
        serializer = OrderSerializer(order)
        return Response(serializer.data)
