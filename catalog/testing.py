"""Small helpers shared by the test suites."""

from decimal import Decimal

from accounts.models import User

from .models import BakeryItem, Ingredient, RecipeLine

PASSWORD = "testpass123"


def make_admin(username="admin"):
    return User.objects.create_user(
        username=username, password=PASSWORD, role=User.Role.ADMIN, is_staff=True
    )


def make_customer(username="customer"):
    return User.objects.create_user(username=username, password=PASSWORD, role=User.Role.CUSTOMER)


def make_ingredient(name, cost_per_kg):
    return Ingredient.objects.create(name=name, cost_per_kg=Decimal(cost_per_kg))


def make_item(name, price, stock=10, weight="1.000", recipe=None, is_active=True):
    item = BakeryItem.objects.create(
        name=name,
        selling_price=Decimal(price),
        stock=stock,
        weight_kg=Decimal(weight),
        is_active=is_active,
    )
    if recipe is None:
        flour, _ = Ingredient.objects.get_or_create(name="Flour", defaults={"cost_per_kg": Decimal("40")})
        recipe = [(flour, "100")]
    for ingredient, pct in recipe:
        RecipeLine.objects.create(item=item, ingredient=ingredient, percentage=Decimal(pct))
    return item
