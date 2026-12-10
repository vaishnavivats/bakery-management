from django.urls import path
from rest_framework.routers import SimpleRouter

from .views import BestSellingView, DiscountRuleViewSet, OrderViewSet

router = SimpleRouter()
router.register("orders", OrderViewSet, basename="order")
router.register("admin/discount-rules", DiscountRuleViewSet, basename="admin-discount-rule")

urlpatterns = [
    path("admin/reports/best-selling/", BestSellingView.as_view(), name="best-selling"),
] + router.urls
