from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from catalog.models import BakeryItem
from catalog.testing import make_admin, make_ingredient, make_item


class IngredientApiTests(APITestCase):
    def setUp(self):
        self.client.force_authenticate(make_admin())

    def test_admin_can_add_and_list_ingredients(self):
        res = self.client.post(
            reverse("admin-ingredient-list"), {"name": "Milk", "cost_per_kg": "60.00"}, format="json"
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)

        res = self.client.get(reverse("admin-ingredient-list"))
        self.assertEqual([i["name"] for i in res.data], ["Milk"])

    def test_ingredient_used_in_recipe_cannot_be_deleted(self):
        flour = make_ingredient("Flour", "40")
        make_item("Bread", "50", recipe=[(flour, "100")])

        res = self.client.delete(reverse("admin-ingredient-detail", args=[flour.id]))
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)


class BakeryItemApiTests(APITestCase):
    def setUp(self):
        self.client.force_authenticate(make_admin())
        self.flour = make_ingredient("Flour", "40.00")
        self.sugar = make_ingredient("Sugar", "50.00")

    def item_payload(self, flour_pct, sugar_pct):
        return {
            "name": "Vanilla Cake",
            "weight_kg": "1.000",
            "selling_price": "450.00",
            "recipe": [
                {"ingredient": self.flour.id, "percentage": flour_pct},
                {"ingredient": self.sugar.id, "percentage": sugar_pct},
            ],
        }

    def test_create_item_returns_percentages_and_prices(self):
        res = self.client.post(reverse("admin-item-list"), self.item_payload("60", "40"), format="json")

        self.assertEqual(res.status_code, status.HTTP_201_CREATED, res.data)
        # flour 0.6 kg * 40 = 24, sugar 0.4 kg * 50 = 20
        self.assertEqual(res.data["cost_price"], "44.00")
        self.assertEqual(res.data["selling_price"], "450.00")
        breakdown = {row["ingredient"]: row["percentage"] for row in res.data["ingredients_breakdown"]}
        self.assertEqual(breakdown, {"Flour": "60.00", "Sugar": "40.00"})

    def test_create_item_with_bad_percentages_fails(self):
        res = self.client.post(reverse("admin-item-list"), self.item_payload("60", "30"), format="json")

        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("recipe", res.data)
        self.assertFalse(BakeryItem.objects.exists())

    def test_update_replaces_the_recipe(self):
        item_id = self.client.post(
            reverse("admin-item-list"), self.item_payload("60", "40"), format="json"
        ).data["id"]

        res = self.client.patch(
            reverse("admin-item-detail", args=[item_id]),
            {"recipe": [{"ingredient": self.flour.id, "percentage": "100"}]},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK, res.data)
        self.assertEqual(len(res.data["ingredients_breakdown"]), 1)
        self.assertEqual(res.data["cost_price"], "40.00")

    def test_restock_adds_to_existing_stock(self):
        item = make_item("Muffin", "80", stock=5)

        res = self.client.post(reverse("admin-item-restock", args=[item.id]), {"quantity": 7}, format="json")

        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data["stock"], 12)

    def test_restock_needs_positive_quantity(self):
        item = make_item("Muffin", "80", stock=5)
        res = self.client.post(reverse("admin-item-restock", args=[item.id]), {"quantity": 0}, format="json")
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
