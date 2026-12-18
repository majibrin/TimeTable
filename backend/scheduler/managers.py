import re

from django.contrib.auth.base_user import BaseUserManager
from django.core.exceptions import ValidationError
from django.core.validators import validate_email


def normalize_email_address(email):
    if not email:
        return None

    email = email.strip().lower()

    if not email:
        return None

    validate_email(email)
    return email


def normalize_phone_number(phone):
    if not phone:
        return None

    phone = re.sub(r'[\s()-]', '', str(phone))

    if not phone:
        return None

    if phone.startswith('00'):
        phone = '+' + phone[2:]
    elif re.fullmatch(r'0[0-9]{10}', phone):
        phone = '+234' + phone[1:]
    elif phone.startswith('234'):
        phone = '+' + phone

    if not re.fullmatch(r'\+[1-9][0-9]{7,14}', phone):
        raise ValidationError(
            'Enter a valid international phone number.'
        )

    return phone


class UserManager(BaseUserManager):
    use_in_migrations = True

    def create_user(
        self,
        username,
        email=None,
        password=None,
        **extra_fields
    ):
        if not username or not username.strip():
            raise ValueError('Username is required.')

        username = self.model.normalize_username(
            username.strip()
        )

        email = normalize_email_address(email)

        extra_fields['phone'] = normalize_phone_number(
            extra_fields.get('phone')
        )

        extra_fields.setdefault('role', 'STUDENT')
        extra_fields.setdefault('is_staff', False)
        extra_fields.setdefault('is_superuser', False)

        user = self.model(
            username=username,
            email=email,
            **extra_fields
        )

        user.set_password(password)
        user.save(using=self._db)

        return user

    def create_superuser(
        self,
        username,
        email=None,
        password=None,
        **extra_fields
    ):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_active', True)
        extra_fields.setdefault('role', 'SUPER_ADMIN')

        if extra_fields.get('is_staff') is not True:
            raise ValueError(
                'Superuser must have is_staff=True.'
            )

        if extra_fields.get('is_superuser') is not True:
            raise ValueError(
                'Superuser must have is_superuser=True.'
            )

        if extra_fields.get('role') != 'SUPER_ADMIN':
            raise ValueError(
                'Superuser must have the SUPER_ADMIN role.'
            )

        if not password:
            raise ValueError(
                'Superuser must have a password.'
            )

        return self.create_user(
            username,
            email,
            password,
            **extra_fields
        )
