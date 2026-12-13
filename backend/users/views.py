from django.contrib.auth import (
    authenticate,
    login,
    logout,
    update_session_auth_hash,
)
from django_rest_passwordreset.views import (
    ResetPasswordConfirm,
    ResetPasswordRequestToken,
    ResetPasswordValidateToken,
)
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import generics, serializers, status
from rest_framework.permissions import (
    AllowAny,
    IsAuthenticated,
)
from rest_framework.response import Response
from rest_framework.views import APIView

from products.services import merge_anonymous_data

from .models import Profile, User
from .serializers import (
    LoginSerializer,
    PasswordChangeSerializer,
    ProfileSerializer,
    UserSerializer,
)


# User
@extend_schema(tags=["Пользователи"])
class RegisterView(generics.CreateAPIView):
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [AllowAny]


@extend_schema(tags=["Пользователи"])
class CurrentUserView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        return self.request.user

    def perform_update(self, serializer):
        password_changed = "password" in serializer.validated_data
        user = serializer.save()
        if password_changed:
            update_session_auth_hash(self.request._request, user)


# Profile
@extend_schema(tags=["Профили пользователей"])
class CurrentProfileView(generics.RetrieveUpdateAPIView):
    serializer_class = ProfileSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        profile, _ = Profile.objects.get_or_create(user=self.request.user)
        return profile


# Auth
@extend_schema(tags=["Аутентификация"])
class LoginView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"]
        password = serializer.validated_data["password"]

        user = authenticate(request, username=email, password=password)
        if user is None:
            return Response(
                {"detail": "Неверный email или пароль"},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        anonymous_session_key = request.session.session_key
        if anonymous_session_key:
            merge_anonymous_data(user, anonymous_session_key)

        login(request, user)
        return Response({"detail": "OK"}, status=status.HTTP_200_OK)


@extend_schema(tags=["Аутентификация"])
class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        logout(request)
        return Response({"detail": "OK"})


@extend_schema(tags=["Аутентификация"])
class PasswordChangeView(generics.UpdateAPIView):
    serializer_class = PasswordChangeSerializer
    model = User
    permission_classes = [IsAuthenticated]

    def get_object(self, queryset=None):
        obj = self.request.user
        return obj

    def update(self, request, *args, **kwargs):
        self.object = self.get_object()
        serializer = self.get_serializer(data=request.data)

        if serializer.is_valid():
            if not self.object.check_password(
                serializer.validated_data.get("old_password")
            ):
                return Response(
                    {"old_password": ["Wrong password."]},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            self.object.set_password(
                serializer.validated_data.get("new_password")
            )
            self.object.save()
            update_session_auth_hash(request._request, self.object)
            response = {
                "status": "success",
                "code": status.HTTP_200_OK,
                "message": "Password updated succesfully",
                "data": [],
            }
            return Response(response)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@extend_schema(
    tags=["Аутентификация"],
    request=inline_serializer(
        name="PasswordResetRequest",
        fields={"email": serializers.EmailField()},
    ),
    responses={
        200: inline_serializer(
            name="PasswordResetResponse",
            fields={"status": serializers.CharField()},
        )
    },
)
class CustomResetPasswordRequestTokenView(ResetPasswordRequestToken):
    pass


@extend_schema(
    tags=["Аутентификация"],
    request=inline_serializer(
        name="PasswordResetConfirm",
        fields={
            "password": serializers.CharField(),
            "token": serializers.CharField(),
        },
    ),
    responses={200: None},
)
class CustomResetPasswordConfirmView(ResetPasswordConfirm):
    pass


@extend_schema(
    tags=["Аутентификация"],
    request=inline_serializer(
        name="PasswordResetValidateToken",
        fields={"token": serializers.CharField()},
    ),
    responses={
        200: inline_serializer(
            name="PasswordResetValidateTokenResponse",
            fields={"status": serializers.CharField()},
        )
    },
)
class CustomResetPasswordValidateTokenView(ResetPasswordValidateToken):
    pass

