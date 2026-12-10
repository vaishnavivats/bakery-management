from rest_framework import serializers

from catalog.models import BakeryItem

from .models import DiscountRule, Order, OrderItem


class OrderLineInputSerializer(serializers.Serializer):
    item = serializers.PrimaryKeyRelatedField(queryset=BakeryItem.objects.filter(is_active=True))
    quantity = serializers.IntegerField(min_value=1)


class PlaceOrderSerializer(serializers.Serializer):
    items = OrderLineInputSerializer(many=True, allow_empty=False)

    def get_quantities(self):
        """Merge repeated items, e.g. two lines of cupcakes become one."""
        quantities = {}
        for line in self.validated_data["items"]:
            item_id = line["item"].id
            quantities[item_id] = quantities.get(item_id, 0) + line["quantity"]
        return quantities


class OrderItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = OrderItem
        fields = ["item", "item_name", "unit_price", "quantity", "line_total"]


class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)

    class Meta:
        model = Order
        fields = ["id", "created_at", "items", "subtotal", "discount_name", "discount_amount", "total"]


class DiscountRuleSerializer(serializers.ModelSerializer):
    class Meta:
        model = DiscountRule
        fields = ["id", "name", "percent_off", "min_order_amount", "min_items", "is_active"]
