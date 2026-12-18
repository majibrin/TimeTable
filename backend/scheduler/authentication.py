from django.contrib.auth import get_user_model
from django.contrib.auth.backends import ModelBackend
from django.core.exceptions import ValidationError
from django.db.models import Q

from .managers import (
    normalize_email_address,
    normalize_phone_number,
)


class IdentifierBackend(ModelBackend):

    def authenticate(
        self,
        request,
        username=None,
        password=None,
        identifier=None,
        **kwargs
    ):
        User = get_user_model()

        identifier = identifier or username

        if not identifier or password is None:
            return None

        identifier = str(identifier).strip()

        if not identifier:
            return None

        query = Q(username=identifier)

        try:
            email = normalize_email_address(identifier)

            if email:
                query |= Q(email=email)

        except ValidationError:
            pass

        try:
            phone = normalize_phone_number(identifier)

            if phone:
                query |= Q(
                    phone=phone,
                    is_phone_verified=True
                )

        except ValidationError:
            pass

        try:
            user = User.objects.get(query)

        except (
            User.DoesNotExist,
            User.MultipleObjectsReturned
        ):
            # Reduce timing differences for invalid accounts.
            User().set_password(password)
            return None

        if (
            user.check_password(password)
            and self.user_can_authenticate(user)
        ):
            return user

        return None
