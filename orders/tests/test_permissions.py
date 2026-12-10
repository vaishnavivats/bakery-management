from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from catalog.testing import make_admin, make_customer, make_item
from orders.services import place_order


class AccessControlTests(APITestCase):
    def setUp(self):
        self.alice = make_customer("alice")
        self.bob = make_customer("bob")
        self.admin = make_admin()
        self.item = make_item("Cupcake", "60.00", stock=20)

    def admin_urls(self):
        return [
            reverse("admin-ingredient-list"),
            reverse("admin-item-list"),
            reverse("admin-item-detail", args=[self.item.id]),
            reverse("admin-discount-rule-list"),
            reverse("best-selling"),
        ]

    def test_customer_cannot_read_admin_apis(self):
        self.client.force_authenticate(self.alice)
        for url in self.admin_urls():
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, status.HTTP_403_FORBIDDEN)

    def test_customer_cannot_write_to_admin_apis(self):
        self.client.force_authenticate(self.alice)

        res = self.client.post(reverse("admin-ingredient-list"), {"name": "Salt", "cost_per_kg": "20"}, format="json")
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

        res = self.client.post(reverse("admin-item-restock", args=[self.item.id]), {"quantity": 100}, format="json")
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)
        self.item.refresh_from_db()
        self.assertEqual(self.item.stock, 20)

    def test_admin_can_use_admin_apis(self):
        self.client.force_authenticate(self.admin)
        for url in self.admin_urls():
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, status.HTTP_200_OK)

    def test_anonymous_user_gets_401(self):
        for url in [reverse("order-list"), reverse("product-list"), reverse("admin-item-list")]:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, status.HTTP_401_UNAUTHORIZED)

    def test_order_history_only_shows_own_orders(self):
        alice_order = place_order(self.alice, {self.item.id: 1})
        place_order(self.bob, {self.item.id: 2})

        self.client.force_authenticate(self.alice)
        res = self.client.get(reverse("order-list"))

        self.assertEqual([o["id"] for o in res.data], [alice_order.id])

    def test_customer_cannot_open_someone_elses_order(self):
        bob_order = place_order(self.bob, {self.item.id: 2})

        self.client.force_authenticate(self.alice)
        res = self.client.get(reverse("order-detail", args=[bob_order.id]))

        self.assertEqual(res.status_code, status.HTTP_404_NOT_FOUND)
