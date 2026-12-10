from rest_framework import mixins, status, viewsets
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsBakeryAdmin

from .models import DiscountRule, Order
from .serializers import DiscountRuleSerializer, OrderSerializer, PlaceOrderSerializer
from .services import OutOfStockError, best_selling_product, place_order


class OrderViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    """
    GET  /api/orders/       -> my order history
    GET  /api/orders/<id>/  -> one of my orders (someone else's order gives 404)
    POST /api/orders/       -> place an order, response is the bill
    """

    serializer_class = OrderSerializer

    def get_queryset(self):
        return Order.objects.filter(customer=self.request.user).prefetch_related("items")

    def create(self, request):
        serializer = PlaceOrderSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            order = place_order(request.user, serializer.get_quantities())
        except OutOfStockError as exc:
            return Response(
                {"detail": "Not enough stock for some items.", "items": exc.shortages},
                status=status.HTTP_409_CONFLICT,
            )

        return Response(OrderSerializer(order).data, status=status.HTTP_201_CREATED)


class DiscountRuleViewSet(viewsets.ModelViewSet):
    queryset = DiscountRule.objects.all()
    serializer_class = DiscountRuleSerializer
    permission_classes = [IsBakeryAdmin]


class BestSellingView(APIView):
    permission_classes = [IsBakeryAdmin]

    def get(self, request):
        return Response({"best_selling": best_selling_product()})
