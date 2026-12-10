from decimal import Decimal as D

from django.test import SimpleTestCase, TestCase

from orders.models import DiscountRule
from orders.services import calculate_bill, find_best_discount


class CalculateBillTests(SimpleTestCase):
    def test_total_for_several_products_and_quantities(self):
        bill = calculate_bill([(D("650.00"), 2), (D("60.00"), 5), (D("80.50"), 3)])

        # 1300 + 300 + 241.50
        self.assertEqual(bill["subtotal"], D("1841.50"))
        self.assertEqual(bill["discount"], D("0.00"))
        self.assertEqual(bill["total"], D("1841.50"))

    def test_discount_is_taken_off_the_subtotal(self):
        rule = DiscountRule(name="Ten off", percent_off=D("10"))
        bill = calculate_bill([(D("650.00"), 2), (D("60.00"), 5), (D("80.50"), 3)], rule)

        self.assertEqual(bill["discount"], D("184.15"))
        self.assertEqual(bill["total"], D("1657.35"))

    def test_discount_is_rounded_to_paise(self):
        rule = DiscountRule(name="Odd", percent_off=D("12.50"))
        bill = calculate_bill([(D("99.99"), 1)], rule)

        # 12.49875 -> 12.50
        self.assertEqual(bill["discount"], D("12.50"))
        self.assertEqual(bill["total"], D("87.49"))


class DiscountRuleSelectionTests(TestCase):
    def setUp(self):
        DiscountRule.objects.create(name="Small order", percent_off=D("5"), min_order_amount=D("500"))
        DiscountRule.objects.create(name="Big order", percent_off=D("10"), min_order_amount=D("1000"))
        DiscountRule.objects.create(name="Bulk", percent_off=D("15"), min_items=10)
        DiscountRule.objects.create(
            name="Switched off", percent_off=D("50"), min_order_amount=D("0"), is_active=False
        )

    def test_no_rule_when_no_threshold_is_met(self):
        self.assertIsNone(find_best_discount(D("400"), 1))

    def test_amount_threshold(self):
        self.assertEqual(find_best_discount(D("600"), 1).name, "Small order")

    def test_highest_applicable_rule_wins(self):
        self.assertEqual(find_best_discount(D("1200"), 2).name, "Big order")
        self.assertEqual(find_best_discount(D("1200"), 12).name, "Bulk")

    def test_threshold_is_inclusive(self):
        self.assertEqual(find_best_discount(D("1000.00"), 1).name, "Big order")

    def test_inactive_rule_is_ignored(self):
        # the 50% rule would match everything if it were active
        self.assertNotEqual(find_best_discount(D("2000"), 20).name, "Switched off")
