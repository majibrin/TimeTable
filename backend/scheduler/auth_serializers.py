from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction

from rest_framework import serializers

from .managers import (
    normalize_email_address,
    normalize_phone_number,
)

User = get_user_model()


class LoginSerializer(serializers.Serializer):
    identifier = serializers.CharField(required=False)
    username = serializers.CharField(required=False)
    password = serializers.CharField(
        write_only=True,
        trim_whitespace=False
    )

    def validate(self, attrs):
        identifier = attrs.get('identifier')
        username = attrs.get('username')

        if identifier and username and identifier != username:
            raise serializers.ValidationError(
                'Provide only one login identifier.'
            )

        identifier = identifier or username

        if not identifier:
            raise serializers.ValidationError({
                'identifier': 'Login identifier is required.'
            })

        attrs['identifier'] = identifier
        return attrs


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(
        write_only=True,
        trim_whitespace=False,
        min_length=8
    )

    email = serializers.EmailField(
        required=False,
        allow_blank=True,
        allow_null=True
    )

    phone = serializers.CharField(
        required=False,
        allow_blank=True,
        allow_null=True
    )

    class Meta:
        model = User
        fields = [
            'id',
            'username',
            'first_name',
            'last_name',
            'email',
            'phone',
            'password',
            'department',
        ]

        extra_kwargs = {
            'first_name': {
                'required': True,
                'allow_blank': False,
            },
            'last_name': {
                'required': True,
                'allow_blank': False,
            },
            'department': {
                'required': True,
                'allow_null': False,
            },
        }

    def validate_email(self, value):
        try:
            value = normalize_email_address(value)
        except ValidationError as exc:
            raise serializers.ValidationError(exc.messages)

        if value and User.objects.filter(email=value).exists():
            raise serializers.ValidationError(
                'This email is already registered.'
            )

        return value

    def validate_phone(self, value):
        try:
            value = normalize_phone_number(value)
        except ValidationError as exc:
            raise serializers.ValidationError(exc.messages)

        if value and User.objects.filter(phone=value).exists():
            raise serializers.ValidationError(
                'This phone number is already registered.'
            )

        return value

    def validate_username(self, value):
        value = User.normalize_username(value.strip())

        if '@' in value or value.lstrip('+').isdigit():
            raise serializers.ValidationError(
                'Username must not resemble an email or phone number.'
            )

        if User.objects.filter(username=value).exists():
            raise serializers.ValidationError(
                'This username is already registered.'
            )

        return value

    def validate(self, attrs):
        candidate = User(
            username=attrs.get('username'),
            email=attrs.get('email'),
            first_name=attrs.get('first_name', ''),
            last_name=attrs.get('last_name', ''),
        )

        try:
            validate_password(attrs['password'], candidate)
        except ValidationError as exc:
            raise serializers.ValidationError({
                'password': exc.messages
            })

        return attrs

    def create(self, validated_data):
        try:
            with transaction.atomic():
                return User.objects.create_user(
                    **validated_data,
                    role=User.RoleChoices.STUDENT
                )

        except IntegrityError:
            raise serializers.ValidationError(
                'An account with these credentials already exists.'
            )


class LogoutSerializer(serializers.Serializer):
    refresh = serializers.CharField(
        write_only=True,
        trim_whitespace=False
    )
