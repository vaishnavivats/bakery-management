from django.contrib import admin

from .models import DiscountRule, Order, OrderItem


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    can_delete = False
    readonly_fields = ["item", "item_name", "unit_price", "quantity", "line_total"]


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ["id", "customer", "created_at", "subtotal", "discount_amount", "total"]
    list_filter = ["created_at"]
    search_fields = ["customer__username"]
    readonly_fields = [
        "customer", "created_at", "subtotal", "discount_rule", "discount_name", "discount_amount", "total",
    ]
    inlines = [OrderItemInline]

    def has_add_permission(self, request):
        # orders should go through the API so stock is checked and deducted
        return False


@admin.register(DiscountRule)
class DiscountRuleAdmin(admin.ModelAdmin):
    list_display = ["name", "percent_off", "min_order_amount", "min_items", "is_active"]
    list_editable = ["is_active"]
