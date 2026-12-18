from django.db import transaction

from rest_framework import generics
from rest_framework.exceptions import ValidationError

from .models import User
from .permissions import IsSuperAdmin
from .user_serializers import (
    UserSerializer,
    UserCreateSerializer,
)


class UserListCreateView(generics.ListCreateAPIView):
    queryset = User.objects.select_related(
        'department'
    ).order_by('role', 'username')

    permission_classes = [IsSuperAdmin]

    def get_serializer_class(self):
        if self.request.method == 'POST':
            return UserCreateSerializer

        return UserSerializer


class UserDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = User.objects.select_related('department')
    serializer_class = UserSerializer
    permission_classes = [IsSuperAdmin]

    def perform_update(self, serializer):
        with transaction.atomic():
            admins = list(
                User.objects.select_for_update()
                .filter(role='SUPER_ADMIN')
                .order_by('pk')
            )

            user = User.objects.select_for_update().get(
                pk=serializer.instance.pk
            )

            serializer.instance = user

            new_role = serializer.validated_data.get(
                'role', user.role
            )

            new_active = serializer.validated_data.get(
                'is_active', user.is_active
            )

            removing_admin = (
                user.role == 'SUPER_ADMIN'
                and (
                    new_role != 'SUPER_ADMIN'
                    or not new_active
                )
            )

            if removing_admin:
                if user.pk == self.request.user.pk:
                    raise ValidationError(
                        'You cannot deactivate or demote your own account.'
                    )

                if not any(
                    admin.is_active and admin.pk != user.pk
                    for admin in admins
                ):
                    raise ValidationError(
                        'At least one active Super Admin is required.'
                    )

            if user.is_superuser and new_role != 'SUPER_ADMIN':
                raise ValidationError(
                    'A Django superuser cannot be demoted here.'
                )

            serializer.save()

    def perform_destroy(self, instance):
        with transaction.atomic():
            admins = list(
                User.objects.select_for_update()
                .filter(role='SUPER_ADMIN')
                .order_by('pk')
            )

            instance = User.objects.select_for_update().get(
                pk=instance.pk
            )

            if instance.pk == self.request.user.pk:
                raise ValidationError(
                    'You cannot delete your own account.'
                )

            if instance.is_superuser:
                raise ValidationError(
                    'Django superusers cannot be deleted here.'
                )

            if instance.role == 'SUPER_ADMIN':
                if not any(
                    admin.is_active and admin.pk != instance.pk
                    for admin in admins
                ):
                    raise ValidationError(
                        'At least one active Super Admin is required.'
                    )

            instance.delete()
