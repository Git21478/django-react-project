import unittest

from django.test import TestCase
from django.urls import resolve

from users.models import User


class HomePageTest(TestCase):
    @unittest.skip("")
    def test_anonymous_users_access(self):
        response = self.client.get("/http://localhost:5173/")
        self.assertRedirects(response, expected_url="/login/")

    def test_authenticated_users_access(self):
        User.objects.create_user(username="testuser", password="testpassword")
        self.client.login(username="testuser", password="testpassword")


class HealthTest(TestCase):
    def test_liveness(self):
        response = self.client.get("/health/")

        self.assertEqual(response.status_code, 200)
        self.assertJSONEqual(response.content, {"status": "ok"})

    def test_deep_health_does_not_use_storage(self):
        match = resolve("/health/deep/")
        self.assertEqual(
            match.func.view_initkwargs["checks"],
            ["health_check.Database", "health_check.Cache"],
        )

        response = self.client.get("/health/deep/")

        self.assertEqual(response.status_code, 200)