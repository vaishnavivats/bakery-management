from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction

from accounts.models import User
from catalog.models import BakeryItem, Ingredient, RecipeLine


INGREDIENTS = {
    "Flour": "40.00",
    "Sugar": "45.00",
    "Butter": "500.00",
    "Eggs": "150.00",
    "Milk": "60.00",
    "Cocoa": "800.00",
}

ITEMS = [
    {
        "name": "Chocolate Cake",
        "weight_kg": "1.000",
        "selling_price": "650.00",
        "stock": 10,
        "recipe": {"Flour": "35", "Sugar": "25", "Butter": "15", "Eggs": "10", "Milk": "10", "Cocoa": "5"},
    },
    {
        "name": "Vanilla Cupcake",
        "weight_kg": "0.080",
        "selling_price": "60.00",
        "stock": 50,
        "recipe": {"Flour": "40", "Sugar": "25", "Butter": "15", "Eggs": "10", "Milk": "10"},
    },
    {
        "name": "Blueberry Muffin",
        "weight_kg": "0.100",
        "selling_price": "80.00",
        "stock": 30,
        "recipe": {"Flour": "45", "Sugar": "20", "Butter": "15", "Eggs": "10", "Milk": "10"},
    },
]


class Command(BaseCommand):
    help = "Create demo users, ingredients and bakery items (safe to run more than once)."

    @transaction.atomic
    def handle(self, *args, **options):
        admin, created = User.objects.get_or_create(
            username="admin",
            defaults={"role": User.Role.ADMIN, "is_staff": True, "is_superuser": True},
        )
        if created:
            admin.set_password("admin12345")
            admin.save()

        customer, created = User.objects.get_or_create(username="customer1")
        if created:
            customer.set_password("customer12345")
            customer.save()

        ingredients = {}
        for name, cost in INGREDIENTS.items():
            ingredients[name], _ = Ingredient.objects.get_or_create(
                name=name, defaults={"cost_per_kg": Decimal(cost)}
            )

        for data in ITEMS:
            item, created = BakeryItem.objects.get_or_create(
                name=data["name"],
                defaults={
                    "weight_kg": Decimal(data["weight_kg"]),
                    "selling_price": Decimal(data["selling_price"]),
                    "stock": data["stock"],
                },
            )
            if created:
                for ing_name, pct in data["recipe"].items():
                    RecipeLine.objects.create(item=item, ingredient=ingredients[ing_name], percentage=Decimal(pct))

        self.stdout.write(self.style.SUCCESS("Demo data ready."))
        self.stdout.write("  admin / admin12345        (admin APIs + /admin/)")
        self.stdout.write("  customer1 / customer12345 (customer APIs)")
