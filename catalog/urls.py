from django.urls import path
from rest_framework.routers import SimpleRouter

from .views import BakeryItemAdminViewSet, IngredientViewSet, ProductListView

router = SimpleRouter()
router.register("admin/ingredients", IngredientViewSet, basename="admin-ingredient")
router.register("admin/items", BakeryItemAdminViewSet, basename="admin-item")

urlpatterns = [
    path("products/", ProductListView.as_view(), name="product-list"),
] + router.urls
