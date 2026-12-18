from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction

from rest_framework import serializers

from .models import User
from .managers import (
    normalize_email_address,
    normalize_phone_number,
)


class UserSerializer(serializers.ModelSerializer):
    department_name = serializers.CharField(
        source='department.name',
        read_only=True,
        default=None
    )

    email = serializers.EmailField(
        required=False,
        allow_null=True,
        allow_blank=True
    )

    phone = serializers.CharField(
        required=False,
        allow_null=True,
        allow_blank=True
    )

    class Meta:
        model = User
        fields = [
            'id',
            'username',
            'email',
            'phone',
            'is_phone_verified',
            'first_name',
            'last_name',
            'role',
            'is_active',
            'department',
            'department_name',
        ]

        read_only_fields = [
            'id',
            'is_phone_verified',
            'department_name',
        ]

    def check_unique(self, field, value):
        if value is None:
            return value

        queryset = User.objects.filter(**{field: value})

        if self.instance:
            queryset = queryset.exclude(pk=self.instance.pk)

        if queryset.exists():
            raise serializers.ValidationError(
                f'This {field} is already registered.'
            )

        return value

    def validate_username(self, value):
        value = User.normalize_username(value.strip())

        if '@' in value or value.lstrip('+').isdigit():
            raise serializers.ValidationError(
                'Username must not resemble an email or phone number.'
            )

        return self.check_unique('username', value)

    def validate_email(self, value):
        try:
            value = normalize_email_address(value)
        except ValidationError as exc:
            raise serializers.ValidationError(exc.messages)

        return self.check_unique('email', value)

    def validate_phone(self, value):
        try:
            value = normalize_phone_number(value)
        except ValidationError as exc:
            raise serializers.ValidationError(exc.messages)

        return self.check_unique('phone', value)

    def validate(self, attrs):
        instance = self.instance

        role = attrs.get(
            'role',
            instance.role if instance else User.RoleChoices.STUDENT
        )

        department = attrs.get(
            'department',
            instance.department if instance else None
        )

        if role in ('STUDENT', 'DEPARTMENT') and not department:
            raise serializers.ValidationError({
                'department': 'Department is required for this role.'
            })

        if instance and instance.is_superuser:
            if role != User.RoleChoices.SUPER_ADMIN:
                raise serializers.ValidationError({
                    'role': 'A Django superuser must retain the SUPER_ADMIN role.'
                })

        return attrs

    def update(self, instance, validated_data):
        try:
            with transaction.atomic():
                return super().update(instance, validated_data)
        except IntegrityError:
            raise serializers.ValidationError(
                'An account with these credentials already exists.'
            )


class UserCreateSerializer(UserSerializer):
    password = serializers.CharField(
        write_only=True,
        min_length=8,
        trim_whitespace=False
    )

    class Meta(UserSerializer.Meta):
        fields = UserSerializer.Meta.fields + ['password']

        extra_kwargs = {
            'first_name': {
                'required': True,
                'allow_blank': False,
            },
            'last_name': {
                'required': True,
                'allow_blank': False,
            },
        }

    def validate(self, attrs):
        attrs = super().validate(attrs)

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
                    **validated_data
                )
        except IntegrityError:
            raise serializers.ValidationError(
                'An account with these credentials already exists.'
            )
