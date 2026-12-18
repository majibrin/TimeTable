from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import (
    User,
    Faculty,
    Department,
    LevelCohort,
    StudentGroup,
    Course,
    Venue,
    AcademicSession,
    Semester,
    TimeSlot,
    ConstraintSetting,
    SessionSlot,
)


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = (
        'username',
        'email',
        'first_name',
        'last_name',
        'role',
        'department',
        'is_active',
        'is_staff',
    )

    list_filter = (
        'role',
        'department',
        'is_active',
        'is_staff',
        'is_superuser',
        'is_phone_verified',
    )

    search_fields = (
        'username',
        'email',
        'phone',
        'first_name',
        'last_name',
    )

    ordering = ('username',)

    readonly_fields = (
        'last_login',
        'date_joined',
        'is_phone_verified',
    )

    fieldsets = BaseUserAdmin.fieldsets + (
        ('Jadwal Account', {
            'fields': (
                'role',
                'department',
                'phone',
                'is_phone_verified',
            ),
        }),
    )

    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        ('Account Details', {
            'fields': (
                'first_name',
                'last_name',
                'email',
                'phone',
                'role',
                'department',
            ),
        }),
    )

    def has_add_permission(self, request):
        return request.user.is_superuser

    def has_change_permission(self, request, obj=None):
        return request.user.is_superuser

    def has_delete_permission(self, request, obj=None):
        # Account deletion is managed through the application API.
        return False


admin.site.register([
    Faculty,
    Department,
    LevelCohort,
    StudentGroup,
    Course,
    Venue,
    AcademicSession,
    Semester,
    TimeSlot,
    ConstraintSetting,
    SessionSlot,
])


admin.site.site_header = 'Jadwal Administration'
admin.site.site_title = 'Jadwal Admin'
admin.site.index_title = 'Academic Timetable Administration'
