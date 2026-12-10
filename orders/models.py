from decimal import Decimal

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from catalog.models import BakeryItem


class DiscountRule(models.Model):
    """
    A rule applies when the order reaches BOTH thresholds.
    If several rules apply, the customer gets the biggest discount (they don't stack).
    """

    name = models.CharField(max_length=100)
    percent_off = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01")), MaxValueValidator(Decimal("100"))],
    )
    min_order_amount = models.DecimalField(
        max_digits=10, decimal_places=2, default=Decimal("0"), validators=[MinValueValidator(Decimal("0"))]
    )
    min_items = models.PositiveIntegerField(default=0, help_text="Minimum total pieces in the order.")
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["-percent_off"]

    def __str__(self):
        return f"{self.name} ({self.percent_off}% off)"


class Order(models.Model):
    customer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="orders")
    created_at = models.DateTimeField(auto_now_add=True)
    subtotal = models.DecimalField(max_digits=12, decimal_places=2)
    discount_rule = models.ForeignKey(DiscountRule, null=True, blank=True, on_delete=models.SET_NULL)
    # copied at order time so the bill doesn't change if the rule is edited later
    discount_name = models.CharField(max_length=100, blank=True)
    discount_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0"))
    total = models.DecimalField(max_digits=12, decimal_places=2)

    class Meta:
        ordering = ["-created_at", "-id"]

    def __str__(self):
        return f"Order #{self.id} by {self.customer}"


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    item = models.ForeignKey(BakeryItem, on_delete=models.PROTECT, related_name="order_items")
    # name and price are copied so old bills stay correct after price changes
    item_name = models.CharField(max_length=100)
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    quantity = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    line_total = models.DecimalField(max_digits=12, decimal_places=2)

    def __str__(self):
        return f"{self.quantity} x {self.item_name}"
