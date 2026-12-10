from decimal import Decimal as D

from django.test import SimpleTestCase, TestCase

from catalog.services import validate_recipe
from catalog.testing import make_ingredient, make_item


class ValidateRecipeTests(SimpleTestCase):
    def test_recipe_adding_up_to_100_is_valid(self):
        self.assertEqual(validate_recipe([(1, D("60")), (2, D("25.50")), (3, D("14.50"))]), [])

    def test_total_below_100_is_rejected(self):
        errors = validate_recipe([(1, D("60")), (2, D("30"))])
        self.assertTrue(any("add up to 100" in e for e in errors))

    def test_total_above_100_is_rejected(self):
        errors = validate_recipe([(1, D("70")), (2, D("40"))])
        self.assertTrue(any("add up to 100" in e for e in errors))

    def test_same_ingredient_twice_is_rejected(self):
        errors = validate_recipe([(1, D("50")), (1, D("50"))])
        self.assertTrue(any("only once" in e for e in errors))

    def test_zero_percentage_is_rejected(self):
        errors = validate_recipe([(1, D("100")), (2, D("0"))])
        self.assertTrue(any("more than 0" in e for e in errors))

    def test_empty_recipe_is_rejected(self):
        self.assertEqual(len(validate_recipe([])), 1)


class CostPriceTests(TestCase):
    def test_cost_price_uses_weight_percentage_and_ingredient_cost(self):
        flour = make_ingredient("Flour", "40.00")
        butter = make_ingredient("Butter", "500.00")
        # 2 kg cake: flour 1 kg * 40 = 40, butter 1 kg * 500 = 500
        cake = make_item("Butter Cake", "900", weight="2.000", recipe=[(flour, "50"), (butter, "50")])

        self.assertEqual(cake.cost_price(), D("540.00"))
