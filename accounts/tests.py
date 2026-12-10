from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from .models import User


class AuthFlowTests(APITestCase):
    def test_register_login_and_call_api_with_token(self):
        res = self.client.post(
            reverse("register"),
            {"username": "riya", "email": "riya@example.com", "password": "strongpass123"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res.data["role"], "customer")
        self.assertNotIn("password", res.data)

        res = self.client.post(
            reverse("login"), {"username": "riya", "password": "strongpass123"}, format="json"
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        token = res.data["access"]

        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
        res = self.client.get(reverse("me"))
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data["username"], "riya")

    def test_signup_cannot_create_an_admin(self):
        res = self.client.post(
            reverse("register"),
            {"username": "sneaky", "password": "strongpass123", "role": "admin"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(User.objects.get(username="sneaky").role, User.Role.CUSTOMER)

    def test_short_password_is_rejected(self):
        res = self.client.post(
            reverse("register"), {"username": "abc", "password": "123"}, format="json"
        )
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("password", res.data)

    def test_wrong_password_gets_401(self):
        User.objects.create_user(username="amit", password="strongpass123")
        res = self.client.post(
            reverse("login"), {"username": "amit", "password": "wrongpass"}, format="json"
        )
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)
