import pytest
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from users.models import Profile, User

pytestmark = pytest.mark.django_db


class TestCurrentUser:
    def test_patch_password_stores_hash(self, api_auth_client, user1):
        url = reverse("current-user")

        response = api_auth_client.patch(
            url,
            {"password": "NewStrongPass!123"},
            format="json",
        )

        assert response.status_code == status.HTTP_200_OK
        user1.refresh_from_db()
        assert user1.password != "NewStrongPass!123"
        assert user1.check_password("NewStrongPass!123")

    def test_patch_weak_password_rejected(self, api_auth_client, user1):
        url = reverse("current-user")

        response = api_auth_client.patch(
            url,
            {"password": "12345678"},
            format="json",
        )

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "password" in response.data
        user1.refresh_from_db()
        assert user1.check_password("testpassword123")

    def test_registration_rejects_weak_password(self, api_client):
        response = api_client.post(
            reverse("registration"),
            {
                "username": "weakuser",
                "email": "weak@mail.ru",
                "password": "12345678",
            },
            format="json",
        )

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "password" in response.data
        assert not User.objects.filter(username="weakuser").exists()


class TestProfile:
    def test_profile_user_is_read_only(
        self, api_auth_client, user1, user2
    ):
        profile = Profile.objects.get(user=user1)
        url = reverse("profile")

        response = api_auth_client.patch(
            url,
            {"user": user2.id, "city": "Moscow"},
            format="json",
        )

        assert response.status_code == status.HTTP_200_OK
        profile.refresh_from_db()
        assert profile.user_id == user1.id
        assert profile.city == "Moscow"


    def test_phone_formats_and_empty_normalization(
        self, api_auth_client, user1, user2
    ):
        url = reverse("profile")
        profile = Profile.objects.get(user=user1)

        response = api_auth_client.patch(
            url, {"phone": "+79991234567"}, format="json"
        )
        assert response.status_code == status.HTTP_200_OK
        profile.refresh_from_db()
        assert profile.phone == "+79991234567"

        response = api_auth_client.patch(
            url, {"phone": "89991234567"}, format="json"
        )
        assert response.status_code == status.HTTP_200_OK
        profile.refresh_from_db()
        assert profile.phone == "89991234567"

        response = api_auth_client.patch(
            url, {"phone": ""}, format="json"
        )
        assert response.status_code == status.HTTP_200_OK
        profile.refresh_from_db()
        assert profile.phone is None

        second_client = APIClient()
        second_client.force_authenticate(user=user2)
        response = second_client.patch(
            url, {"phone": ""}, format="json"
        )
        assert response.status_code == status.HTTP_200_OK
        assert Profile.objects.get(user=user2).phone is None

    def test_invalid_phone_is_rejected(self, api_auth_client, user1):
        response = api_auth_client.patch(
            reverse("profile"),
            {"phone": "not-a-phone"},
            format="json",
        )

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "phone" in response.data

    def test_profile_is_created_on_demand(self, api_auth_client, user1):
        Profile.objects.filter(user=user1).delete()

        response = api_auth_client.get(reverse("profile"))

        assert response.status_code == status.HTTP_200_OK
        assert Profile.objects.filter(user=user1).exists()


class TestPasswordChange:
    def test_weak_new_password_rejected(self, api_auth_client, user1):
        url = reverse("password-change")

        response = api_auth_client.put(
            url,
            {
                "old_password": "testpassword123",
                "new_password": "12345678",
            },
            format="json",
        )

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "new_password" in response.data
        user1.refresh_from_db()
        assert user1.check_password("testpassword123")
