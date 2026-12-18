import datetime

from rest_framework import serializers

from .models import (
    Course, SessionSlot, Venue, Department,
    LevelCohort, StudentGroup, Semester
)


class StudentGroupSerializer(serializers.ModelSerializer):
    departments_detail = serializers.SerializerMethodField()

    class Meta:
        model = StudentGroup
        fields = [
            'id', 'level', 'scheme', 'name',
            'departments', 'departments_detail'
        ]

    def get_departments_detail(self, obj):
        return [
            {'id': d.id, 'name': d.name}
            for d in obj.departments.all()
        ]


class CourseSerializer(serializers.ModelSerializer):
    unit = serializers.IntegerField(min_value=1, max_value=3)

    cohorts = serializers.PrimaryKeyRelatedField(
        many=True,
        queryset=LevelCohort.objects.all(),
        allow_empty=False
    )

    student_groups = serializers.PrimaryKeyRelatedField(
        many=True,
        queryset=StudentGroup.objects.all(),
        required=False
    )

    cohorts_detail = serializers.SerializerMethodField()
    student_groups_detail = serializers.SerializerMethodField()

    department_name = serializers.CharField(
        source='department.name',
        read_only=True,
        default=None
    )

    class Meta:
        model = Course
        fields = [
            'id', 'title', 'code', 'unit',
            'department', 'department_name',
            'cohorts', 'cohorts_detail',
            'student_groups', 'student_groups_detail',
            'has_practical', 'status', 'officer_note'
        ]
        read_only_fields = ['status', 'officer_note']

    def validate_code(self, value):
        value = value.strip().upper()

        qs = Course.objects.filter(code__iexact=value)

        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)

        if qs.exists():
            raise serializers.ValidationError(
                "A course with this code already exists."
            )

        return value

    def validate(self, attrs):
        instance = self.instance

        cohorts = attrs.get(
            'cohorts',
            list(instance.cohorts.all()) if instance else []
        )

        groups = attrs.get(
            'student_groups',
            list(instance.student_groups.all()) if instance else []
        )

        levels = {cohort.level for cohort in cohorts}

        if not cohorts:
            raise serializers.ValidationError({
                'cohorts': 'Assign at least one cohort.'
            })

        for group in groups:
            if group.level not in levels:
                raise serializers.ValidationError({
                    'student_groups':
                        f"Group {group.name} does not match the course level."
                })

            if group.scheme == 'COURSE_SPECIFIC':
                courses = Course.objects.filter(
                    student_groups=group
                )

                if instance:
                    courses = courses.exclude(pk=instance.pk)

                if courses.exists():
                    raise serializers.ValidationError({
                        'student_groups':
                            f"Group {group.name} belongs to another course."
                    })

        return attrs

    def get_cohorts_detail(self, obj):
        return [
            {
                'id': c.id,
                'label': f"{c.department.name} — {c.level}"
            }
            for c in obj.cohorts.all()
        ]

    def get_student_groups_detail(self, obj):
        return [
            {
                'id': g.id,
                'label': (
                    f"{g.level} "
                    f"{g.get_scheme_display()} — {g.name}"
                )
            }
            for g in obj.student_groups.all()
        ]


class VenueSerializer(serializers.ModelSerializer):
    capacity = serializers.IntegerField(min_value=1)
    faculty_name = serializers.SerializerMethodField()
    department_name = serializers.SerializerMethodField()

    class Meta:
        model = Venue
        fields = [
            'id', 'name', 'capacity',
            'faculty', 'faculty_name',
            'department', 'department_name',
            'status', 'officer_note'
        ]
        read_only_fields = ['status', 'officer_note']

    def validate(self, attrs):
        instance = self.instance

        department = attrs.get(
            'department',
            getattr(instance, 'department', None)
        )

        faculty = attrs.get(
            'faculty',
            getattr(instance, 'faculty', None)
        )

        request = self.context.get('request')

        if request and getattr(request.user, 'role', None) == 'DEPARTMENT':
            department = request.user.department

        if department:
            if faculty and department.faculty_id != faculty.id:
                raise serializers.ValidationError({
                    'faculty': 'Department does not belong to this faculty.'
                })

            attrs['faculty'] = department.faculty

        return attrs

    def get_faculty_name(self, obj):
        return obj.faculty.name if obj.faculty else None

    def get_department_name(self, obj):
        return obj.department.name if obj.department else None


class LevelCohortSerializer(serializers.ModelSerializer):
    student_count = serializers.IntegerField(min_value=0)

    department_name = serializers.CharField(
        source='department.name', read_only=True
    )

    department_code = serializers.CharField(
        source='department.code', read_only=True
    )

    faculty_name = serializers.CharField(
        source='department.faculty.name', read_only=True
    )

    class Meta:
        model = LevelCohort
        fields = [
            'id', 'department', 'department_name',
            'department_code', 'faculty_name',
            'level', 'student_count'
        ]


class DepartmentWithCohortsSerializer(serializers.ModelSerializer):
    cohorts = serializers.SerializerMethodField()

    faculty_name = serializers.CharField(
        source='faculty.name', read_only=True
    )

    class Meta:
        model = Department
        fields = [
            'id', 'name', 'code', 'faculty',
            'faculty_name', 'cohorts'
        ]

    def get_cohorts(self, obj):
        cohorts = LevelCohort.objects.filter(
            department=obj
        ).order_by('level')

        return [
            {
                'id': c.id,
                'level': c.level,
                'student_count': c.student_count
            }
            for c in cohorts
        ]


class SessionSlotSerializer(serializers.ModelSerializer):
    duration = serializers.IntegerField(
        min_value=1,
        max_value=5
    )

    course_detail = serializers.SerializerMethodField()

    course_code = serializers.CharField(
        source='course.code', read_only=True
    )

    course_title = serializers.CharField(
        source='course.title', read_only=True
    )

    venue_name = serializers.SerializerMethodField()
    cohort_detail = serializers.SerializerMethodField()
    student_group_detail = serializers.SerializerMethodField()

    semester_name = serializers.CharField(
        source='semester.name',
        read_only=True,
        default=None
    )

    class Meta:
        model = SessionSlot
        fields = [
            'id', 'course', 'course_detail',
            'course_code', 'course_title',
            'venue', 'venue_name',
            'cohort', 'cohort_detail',
            'student_group', 'student_group_detail',
            'semester', 'semester_name',
            'day', 'start_time', 'duration',
            'is_published'
        ]
        read_only_fields = ['is_published']

    def get_course_detail(self, obj):
        return str(obj.course) if obj.course else None

    def get_venue_name(self, obj):
        return obj.venue.name if obj.venue else 'TBD'

    def get_cohort_detail(self, obj):
        if obj.cohort:
            return f"{obj.cohort.department.code} {obj.cohort.level}"
        return None

    def get_student_group_detail(self, obj):
        if obj.student_group:
            return (
                f"{obj.student_group.level} "
                f"{obj.student_group.get_scheme_display()} "
                f"— {obj.student_group.name}"
            )
        return None

    def validate(self, attrs):
        instance = self.instance

        def get_value(field, default=None):
            return attrs.get(
                field,
                getattr(instance, field, default)
            )

        course = get_value('course')
        venue = get_value('venue')
        cohort = get_value('cohort')
        group = get_value('student_group')
        semester = get_value('semester')
        day = get_value('day')
        start = get_value('start_time')
        duration = get_value('duration', 1)

        if not semester:
            semester = Semester.objects.filter(
                is_active=True
            ).first()

        if not semester:
            raise serializers.ValidationError({
                'semester': 'No active semester configured.'
            })

        attrs['semester'] = semester

        if not course or course.status != 'APPROVED':
            raise serializers.ValidationError({
                'course': 'An approved course is required.'
            })

        if not venue or venue.status != 'APPROVED':
            raise serializers.ValidationError({
                'venue': 'An approved venue is required.'
            })

        if bool(cohort) == bool(group):
            raise serializers.ValidationError(
                "Select either a cohort or a student group."
            )

        if cohort and not course.cohorts.filter(pk=cohort.pk).exists():
            raise serializers.ValidationError({
                'cohort': 'Cohort is not assigned to this course.'
            })

        if group:
            if not course.cohorts.filter(level=group.level).exists():
                raise serializers.ValidationError({
                    'student_group': 'Group level does not match the course.'
                })

            if group.scheme == 'COURSE_SPECIFIC':
                if not course.student_groups.filter(pk=group.pk).exists():
                    raise serializers.ValidationError({
                        'student_group': 'Group is not assigned to this course.'
                    })

        if not start:
            raise serializers.ValidationError({
                'start_time': 'Start time is required.'
            })

        if start.minute or start.second or start.microsecond:
            raise serializers.ValidationError({
                'start_time': 'Lectures must start on a full hour.'
            })

        if duration < 1 or duration > 5:
            raise serializers.ValidationError({
                'duration': 'Invalid lecture duration.'
            })

        start_hour = start.hour
        end_hour = start_hour + duration

        if start_hour < 8 or end_hour > 18:
            raise serializers.ValidationError({
                'start_time': 'Lectures must fall within 08:00–18:00.'
            })

        if start_hour < 14 and end_hour > 13:
            raise serializers.ValidationError({
                'start_time': 'Conflicts with the 13:00–14:00 break.'
            })

        slots = SessionSlot.objects.filter(
            semester=semester,
            day=day,
            is_published=False
        ).exclude(start_time__isnull=True)

        if instance:
            slots = slots.exclude(pk=instance.pk)

        for slot in slots:
            slot_start = (
                slot.start_time.hour
                + slot.start_time.minute / 60
                + slot.start_time.second / 3600
            )
            slot_end = slot_start + slot.duration

            if start_hour >= slot_end or end_hour <= slot_start:
                continue

            if slot.venue_id == venue.id:
                raise serializers.ValidationError({
                    'venue': 'Venue is already occupied during this time.'
                })

            if cohort and slot.cohort_id == cohort.id:
                raise serializers.ValidationError({
                    'cohort': 'Cohort already has a lecture during this time.'
                })

            if group and slot.student_group_id == group.id:
                raise serializers.ValidationError({
                    'student_group':
                        'Student group already has a lecture during this time.'
                })

        return attrs
