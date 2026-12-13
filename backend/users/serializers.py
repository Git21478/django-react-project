import re

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from .models import Profile, User

PHONE_RE = re.compile(r"^\+?\d{10,11}$")


class UserSerializer(serializers.ModelSerializer):
    is_admin = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ["id", "email", "username", "password", "is_admin"]
        extra_kwargs = {"password": {"write_only": True}}

    def to_internal_value(self, data):
        if "email" in data and isinstance(data["email"], str):
            data = data.copy()
            data["email"] = data["email"].strip().lower()
        return super().to_internal_value(data)

    def validate_email(self, value):
        return value.strip().lower()

    def validate(self, attrs):
        password = attrs.get("password")
        if password:
            user = self.instance or User(
                email=attrs.get("email", ""),
                username=attrs.get("username", ""),
            )
            try:
                validate_password(password, user)
            except DjangoValidationError as error:
                raise serializers.ValidationError(
                    {"password": error.messages}
                )
        return attrs

    def create(self, validated_data):
        user = User.objects.create_user(**validated_data)
        return user

    def update(self, instance, validated_data):
        password = validated_data.pop("password", None)
        user = super().update(instance, validated_data)
        if password:
            user.set_password(password)
            user.save(update_fields=["password"])
        return user

    def get_is_admin(self, obj):
        return obj.is_staff or obj.is_superuser


class ProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = Profile
        fields = ["user", "avatar", "phone", "city"]
        read_only_fields = ["user"]

    def validate_phone(self, value):
        if value in (None, ""):
            return None
        value = value.strip()
        if not PHONE_RE.fullmatch(value):
            raise serializers.ValidationError(
                "Введите номер телефона в формате +79991234567 или 89991234567"
            )
        return value


class PasswordChangeSerializer(serializers.Serializer):
    model = User

    old_password = serializers.CharField(required=True)
    new_password = serializers.CharField(required=True)

    def validate_new_password(self, value):
        request = self.context.get("request")
        user = getattr(request, "user", None)
        validate_password(value, user)
        return value


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, style={"input_type": "password"})

    def validate_email(self, value):
        return value.strip().lower()
