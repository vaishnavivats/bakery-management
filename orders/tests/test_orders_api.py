from decimal import Decimal as D

from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from catalog.testing import make_admin, make_customer, make_item
from orders.models import DiscountRule, Order
from orders.services import best_selling_product, place_order


class PlaceOrderTests(APITestCase):
    def setUp(self):
        self.customer = make_customer()
        self.cake = make_item("Chocolate Cake", "650.00", stock=5)
        self.cupcake = make_item("Cupcake", "60.00", stock=10)
        self.client.force_authenticate(self.customer)
        self.url = reverse("order-list")

    def order(self, *lines):
        payload = {"items": [{"item": item.id, "quantity": qty} for item, qty in lines]}
        return self.client.post(self.url, payload, format="json")

    def test_order_returns_bill_and_deducts_stock(self):
        res = self.order((self.cake, 2), (self.cupcake, 3))

        self.assertEqual(res.status_code, status.HTTP_201_CREATED, res.data)
        self.assertEqual(res.data["subtotal"], "1480.00")
        self.assertEqual(res.data["total"], "1480.00")
        self.assertEqual(len(res.data["items"]), 2)

        self.cake.refresh_from_db()
        self.cupcake.refresh_from_db()
        self.assertEqual(self.cake.stock, 3)
        self.assertEqual(self.cupcake.stock, 7)

    def test_discount_shows_on_the_bill(self):
        DiscountRule.objects.create(name="Festive", percent_off=D("10"), min_order_amount=D("1000"))

        res = self.order((self.cake, 2))

        self.assertEqual(res.data["discount_name"], "Festive")
        self.assertEqual(res.data["discount_amount"], "130.00")
        self.assertEqual(res.data["total"], "1170.00")

    def test_same_item_on_two_lines_is_merged(self):
        res = self.order((self.cupcake, 2), (self.cupcake, 3))

        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(len(res.data["items"]), 1)
        self.assertEqual(res.data["items"][0]["quantity"], 5)
        self.cupcake.refresh_from_db()
        self.assertEqual(self.cupcake.stock, 5)

    def test_insufficient_stock_rejects_order_and_leaves_inventory_alone(self):
        # cake is fine, cupcakes are short - nothing should be deducted
        res = self.order((self.cake, 2), (self.cupcake, 11))

        self.assertEqual(res.status_code, status.HTTP_409_CONFLICT)
        self.assertEqual(res.data["items"][0]["name"], "Cupcake")
        self.assertEqual(res.data["items"][0]["available"], 10)

        self.cake.refresh_from_db()
        self.cupcake.refresh_from_db()
        self.assertEqual(self.cake.stock, 5)
        self.assertEqual(self.cupcake.stock, 10)
        self.assertFalse(Order.objects.exists())

    def test_inactive_item_cannot_be_ordered(self):
        old = make_item("Old Bun", "20.00", stock=10, is_active=False)
        res = self.order((old, 1))
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_empty_order_is_rejected(self):
        res = self.client.post(self.url, {"items": []}, format="json")
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_zero_quantity_is_rejected(self):
        res = self.order((self.cake, 0))
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_product_list_hides_out_of_stock_and_inactive_items(self):
        make_item("Sold Out Tart", "90.00", stock=0)
        make_item("Hidden Bun", "20.00", stock=5, is_active=False)

        res = self.client.get(reverse("product-list"))

        self.assertEqual([p["name"] for p in res.data], ["Chocolate Cake", "Cupcake"])
        self.assertNotIn("cost_price", res.data[0])


class BestSellingTests(APITestCase):
    def setUp(self):
        self.customer = make_customer()
        self.cake = make_item("Cake", "500.00", stock=50)
        self.cupcake = make_item("Cupcake", "50.00", stock=50)

    def test_none_before_any_orders(self):
        self.assertIsNone(best_selling_product())

    def test_counts_units_across_orders(self):
        place_order(self.customer, {self.cake.id: 4})
        place_order(self.customer, {self.cupcake.id: 3})
        place_order(self.customer, {self.cupcake.id: 2, self.cake.id: 1})

        # cupcakes: 5 units, cake: 5 units -> tie goes to the lower id (cake)
        self.assertEqual(best_selling_product()["name"], "Cake")

        place_order(self.customer, {self.cupcake.id: 1})
        top = best_selling_product()
        self.assertEqual(top["name"], "Cupcake")
        self.assertEqual(top["units_sold"], 6)

    def test_admin_endpoint(self):
        place_order(self.customer, {self.cupcake.id: 3})
        self.client.force_authenticate(make_admin())

        res = self.client.get(reverse("best-selling"))

        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data["best_selling"]["name"], "Cupcake")
