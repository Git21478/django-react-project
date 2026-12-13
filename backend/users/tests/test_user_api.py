import pytest
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from users.models import Profile, User

pytestmark = pytest.mark.django_db


class TestLogin:
    def test_inactive_user_cannot_login(self, api_client, user1):
        user1.is_active = False
        user1.save(update_fields=["is_active"])

        response = api_client.post(
            reverse("login"),
            {"email": user1.email, "password": "testpassword123"},
            format="json",
        )

        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_login_email_is_case_insensitive(self, api_client, user1):
        response = api_client.post(
            reverse("login"),
            {"email": user1.email.upper(), "password": "testpassword123"},
            format="json",
        )

        assert response.status_code == status.HTTP_200_OK

    def test_registration_normalizes_email(self, api_client):
        response = api_client.post(
            reverse("registration"),
            {
                "username": "caseuser",
                "email": "Case.User@Mail.RU",
                "password": "StrongPass!123",
            },
            format="json",
        )

        assert response.status_code == status.HTTP_201_CREATED
        assert User.objects.get(username="caseuser").email == (
            "case.user@mail.ru"
        )

    def test_registration_rejects_case_insensitive_duplicate(
        self, api_client, user1
    ):
        response = api_client.post(
            reverse("registration"),
            {
                "username": "duplicateuser",
                "email": user1.email.upper(),
                "password": "StrongPass!123",
            },
            format="json",
        )

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "email" in response.data


class TestCurrentUser:
    def test_patch_password_keeps_session(self, api_client, user1):
        login_response = api_client.post(
            reverse("login"),
            {"email": user1.email, "password": "testpassword123"},
            format="json",
        )
        assert login_response.status_code == status.HTTP_200_OK

        response = api_client.patch(
            reverse("current-user"),
            {"password": "NewStrongPass!123"},
            format="json",
        )

        assert response.status_code == status.HTTP_200_OK
        assert api_client.get(reverse("current-user")).status_code == (
            status.HTTP_200_OK
        )

    def test_patch_username_keeps_session(self, api_client, user1):
        login_response = api_client.post(
            reverse("login"),
            {"email": user1.email, "password": "testpassword123"},
            format="json",
        )
        assert login_response.status_code == status.HTTP_200_OK

        response = api_client.patch(
            reverse("current-user"),
            {"username": "renamed_user"},
            format="json",
        )

        assert response.status_code == status.HTTP_200_OK
        assert api_client.get(reverse("current-user")).status_code == (
            status.HTTP_200_OK
        )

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

    def test_password_change_keeps_session(self, api_client, user1):
        login_response = api_client.post(
            reverse("login"),
            {"email": user1.email, "password": "testpassword123"},
            format="json",
        )
        assert login_response.status_code == status.HTTP_200_OK

        response = api_client.put(
            reverse("password-change"),
            {
                "old_password": "testpassword123",
                "new_password": "NewStrongPass!123",
            },
            format="json",
        )

        assert response.status_code == status.HTTP_200_OK
        assert api_client.get(reverse("current-user")).status_code == (
            status.HTTP_200_OK
        )
