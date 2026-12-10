from django.db import transaction
from rest_framework import generics, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from accounts.permissions import IsBakeryAdmin

from .models import BakeryItem, Ingredient
from .serializers import (
    BakeryItemSerializer,
    IngredientSerializer,
    ProductSerializer,
    RestockSerializer,
)


class IngredientViewSet(viewsets.ModelViewSet):
    queryset = Ingredient.objects.all()
    serializer_class = IngredientSerializer
    permission_classes = [IsBakeryAdmin]

    def perform_destroy(self, instance):
        if instance.recipe_lines.exists():
            raise ValidationError({"detail": "This ingredient is used in a recipe and can't be deleted."})
        instance.delete()


class BakeryItemAdminViewSet(viewsets.ModelViewSet):
    queryset = BakeryItem.objects.prefetch_related("recipe_lines__ingredient")
    serializer_class = BakeryItemSerializer
    permission_classes = [IsBakeryAdmin]

    def perform_destroy(self, instance):
        if instance.order_items.exists():
            raise ValidationError(
                {"detail": "This item has been ordered before. Set is_active to false instead of deleting it."}
            )
        instance.delete()

    @action(detail=True, methods=["post"])
    def restock(self, request, pk=None):
        serializer = RestockSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        with transaction.atomic():
            # lock the row so a restock and an order can't overwrite each other
            item = BakeryItem.objects.select_for_update().get(pk=self.get_object().pk)
            item.stock += serializer.validated_data["quantity"]
            item.save(update_fields=["stock"])

        return Response({"id": item.id, "name": item.name, "stock": item.stock})


class ProductListView(generics.ListAPIView):
    serializer_class = ProductSerializer
    queryset = BakeryItem.objects.filter(is_active=True, stock__gt=0)
