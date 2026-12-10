from decimal import Decimal

from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from .services import ingredient_cost, to_money


class Ingredient(models.Model):
    name = models.CharField(max_length=100, unique=True)
    # everything is priced per kg to keep the cost maths simple
    cost_per_kg = models.DecimalField(
        max_digits=10, decimal_places=2, validators=[MinValueValidator(Decimal("0"))]
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class BakeryItem(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    weight_kg = models.DecimalField(
        max_digits=6,
        decimal_places=3,
        validators=[MinValueValidator(Decimal("0.001"))],
        help_text="Weight of a single piece, used to work out the cost price.",
    )
    selling_price = models.DecimalField(
        max_digits=10, decimal_places=2, validators=[MinValueValidator(Decimal("0"))]
    )
    stock = models.PositiveIntegerField(default=0, help_text="Pieces ready to sell.")
    is_active = models.BooleanField(default=True)
    ingredients = models.ManyToManyField(
        Ingredient, through="RecipeLine", related_name="bakery_items"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name

    def line_cost(self, line):
        return to_money(ingredient_cost(self.weight_kg, line.percentage, line.ingredient.cost_per_kg))

    def cost_price(self):
        total = sum(
            (
                ingredient_cost(self.weight_kg, line.percentage, line.ingredient.cost_per_kg)
                for line in self.recipe_lines.all()
            ),
            Decimal("0"),
        )
        return to_money(total)


class RecipeLine(models.Model):
    item = models.ForeignKey(BakeryItem, on_delete=models.CASCADE, related_name="recipe_lines")
    ingredient = models.ForeignKey(Ingredient, on_delete=models.PROTECT, related_name="recipe_lines")
    percentage = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01")), MaxValueValidator(Decimal("100"))],
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["item", "ingredient"], name="unique_ingredient_per_item"),
        ]

    def __str__(self):
        return f"{self.item} - {self.ingredient} ({self.percentage}%)"
