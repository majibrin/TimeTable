from rest_framework.permissions import BasePermission


class RolePermission(BasePermission):
    allowed_roles = ()

    def has_permission(self, request, view):
        user = request.user

        return bool(
            user
            and user.is_authenticated
            and user.is_active
            and user.role in self.allowed_roles
        )


class IsSuperAdmin(RolePermission):
    allowed_roles = ('SUPER_ADMIN',)


class IsTimetableOfficer(RolePermission):
    allowed_roles = (
        'SUPER_ADMIN',
        'TIMETABLE_OFFICER',
    )


class IsDepartment(RolePermission):
    allowed_roles = ('DEPARTMENT',)


class IsStudent(RolePermission):
    allowed_roles = ('STUDENT',)


class CanSubmitAcademicResources(RolePermission):
    allowed_roles = (
        'SUPER_ADMIN',
        'TIMETABLE_OFFICER',
        'DEPARTMENT',
    )
