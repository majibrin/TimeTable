from django.db import models
from django.contrib.auth.models import AbstractUser

from .managers import (
    UserManager,
    normalize_email_address,
    normalize_phone_number,
)


LEVEL_CHOICES = [
    ("100L", "100 Level"),
    ("200L", "200 Level"),
    ("300L", "300 Level"),
    ("400L", "400 Level"),
    ("500L", "500 Level"),
]


class Faculty(models.Model):
    name = models.CharField(max_length=100, unique=True)
    code = models.CharField(max_length=10, unique=True)

    def __str__(self):
        return f"{self.name} ({self.code})"


class Department(models.Model):
    name = models.CharField(max_length=100, unique=True)
    code = models.CharField(max_length=10, unique=True)
    faculty = models.ForeignKey(
        Faculty,
        on_delete=models.CASCADE
    )

    def __str__(self):
        return f"{self.name} ({self.code})"


class User(AbstractUser):
    class RoleChoices(models.TextChoices):
        SUPER_ADMIN = 'SUPER_ADMIN', 'Super Admin'
        TIMETABLE_OFFICER = 'TIMETABLE_OFFICER', 'Timetable Officer'
        DEPARTMENT = 'DEPARTMENT', 'Department'
        STUDENT = 'STUDENT', 'Student'

    email = models.EmailField(
        max_length=254,
        unique=True,
        null=True,
        blank=True
    )

    phone = models.CharField(
        max_length=16,
        unique=True,
        null=True,
        blank=True
    )

    is_phone_verified = models.BooleanField(
        default=False
    )

    role = models.CharField(
        max_length=20,
        choices=RoleChoices.choices,
        default=RoleChoices.STUDENT
    )

    department = models.ForeignKey(
        Department,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='users'
    )

    objects = UserManager()

    USERNAME_FIELD = 'username'
    REQUIRED_FIELDS = []

    def clean(self):
        super().clean()
        self.email = normalize_email_address(self.email)
        self.phone = normalize_phone_number(self.phone)

        if not self.phone:
            self.is_phone_verified = False

    def save(self, *args, **kwargs):
        self.email = normalize_email_address(self.email)
        self.phone = normalize_phone_number(self.phone)

        if not self.phone:
            self.is_phone_verified = False

        elif self.pk:
            previous_phone = (
                type(self).objects
                .filter(pk=self.pk)
                .values_list('phone', flat=True)
                .first()
            )

            if previous_phone != self.phone:
                self.is_phone_verified = False

        update_fields = kwargs.get('update_fields')

        if update_fields is not None:
            update_fields = set(update_fields)

            if 'phone' in update_fields:
                update_fields.add('is_phone_verified')

            kwargs['update_fields'] = update_fields

        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.username} ({self.role})"


class SubmissionStatus(models.TextChoices):
    PENDING = 'PENDING', 'Pending'
    APPROVED = 'APPROVED', 'Approved'
    REJECTED = 'REJECTED', 'Rejected'


class AcademicSession(models.Model):
    name = models.CharField(max_length=20, unique=True)
    is_active = models.BooleanField(default=False)

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if self.is_active:
            AcademicSession.objects.exclude(
                pk=self.pk
            ).update(is_active=False)

        super().save(*args, **kwargs)


class Semester(models.Model):
    class SemesterChoices(models.TextChoices):
        FIRST = 'FIRST', 'First Semester'
        SECOND = 'SECOND', 'Second Semester'

    session = models.ForeignKey(
        AcademicSession,
        on_delete=models.CASCADE,
        related_name='semesters'
    )

    name = models.CharField(
        max_length=10,
        choices=SemesterChoices.choices
    )

    is_active = models.BooleanField(default=False)

    class Meta:
        unique_together = ('session', 'name')

    def __str__(self):
        return f"{self.session.name} — {self.name}"

    def save(self, *args, **kwargs):
        if self.is_active:
            Semester.objects.exclude(
                pk=self.pk
            ).update(is_active=False)

        super().save(*args, **kwargs)


class TimeSlot(models.Model):
    hour = models.IntegerField()
    label = models.CharField(max_length=20)
    is_break = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['hour']

    def __str__(self):
        return self.label


class LevelCohort(models.Model):
    department = models.ForeignKey(
        Department,
        on_delete=models.CASCADE
    )

    level = models.CharField(
        max_length=4,
        choices=LEVEL_CHOICES,
        default="100L"
    )

    student_count = models.IntegerField(default=0)

    class Meta:
        unique_together = ('department', 'level')

    def __str__(self):
        return f"{self.department.code} ({self.level})"


class StudentGroup(models.Model):
    """A named scheduling group defined by the Timetable Officer."""

    class SchemeChoices(models.TextChoices):
        GENERAL = 'GENERAL', 'General Group'
        COURSE_SPECIFIC = 'COURSE_SPECIFIC', 'Course-Specific Group'
        PRACTICAL = 'PRACTICAL', 'Practical Group'

    level = models.CharField(
        max_length=4,
        choices=LEVEL_CHOICES
    )

    scheme = models.CharField(
        max_length=20,
        choices=SchemeChoices.choices
    )

    name = models.CharField(max_length=20)

    departments = models.ManyToManyField(
        Department,
        related_name='student_groups',
        blank=True
    )

    def __str__(self):
        return f"{self.level} {self.get_scheme_display()} — {self.name}"


class Course(models.Model):
    title = models.CharField(max_length=100)
    code = models.CharField(max_length=15, unique=True)
    unit = models.IntegerField()

    department = models.ForeignKey(
        Department,
        on_delete=models.CASCADE,
        related_name='courses',
        null=True,
        blank=True
    )

    cohorts = models.ManyToManyField(
        LevelCohort,
        related_name='courses',
        blank=True
    )

    student_groups = models.ManyToManyField(
        StudentGroup,
        related_name='courses',
        blank=True
    )

    has_practical = models.BooleanField(default=False)

    status = models.CharField(
        max_length=10,
        choices=SubmissionStatus.choices,
        default=SubmissionStatus.PENDING
    )

    officer_note = models.TextField(
        null=True,
        blank=True
    )

    def __str__(self):
        return f"{self.code} - {self.title} ({self.unit} C.U)"


class Venue(models.Model):
    name = models.CharField(max_length=50, unique=True)
    capacity = models.IntegerField()

    faculty = models.ForeignKey(
        Faculty,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    department = models.ForeignKey(
        Department,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    status = models.CharField(
        max_length=10,
        choices=SubmissionStatus.choices,
        default=SubmissionStatus.PENDING
    )

    officer_note = models.TextField(
        null=True,
        blank=True
    )

    def __str__(self):
        return f"{self.name} (Cap: {self.capacity})"


class ConstraintSetting(models.Model):
    class TypeChoices(models.TextChoices):
        HARD = 'HARD', 'Hard Constraint'
        SOFT = 'SOFT', 'Soft Constraint'

    name = models.CharField(max_length=100, unique=True)

    constraint_type = models.CharField(
        max_length=4,
        choices=TypeChoices.choices
    )

    weight = models.IntegerField(default=1000)
    enabled = models.BooleanField(default=True)
    description = models.TextField(blank=True)

    def __str__(self):
        return f"{self.name} ({self.constraint_type}, w={self.weight})"


class SessionSlot(models.Model):
    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE
    )

    venue = models.ForeignKey(
        Venue,
        on_delete=models.RESTRICT,
        null=True,
        blank=True
    )

    cohort = models.ForeignKey(
        LevelCohort,
        on_delete=models.RESTRICT,
        null=True,
        blank=True,
        related_name='session_slots'
    )

    student_group = models.ForeignKey(
        StudentGroup,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='session_slots'
    )

    semester = models.ForeignKey(
        Semester,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    day = models.CharField(
        max_length=3,
        choices=[
            ("MON", "Monday"),
            ("TUE", "Tuesday"),
            ("WED", "Wednesday"),
            ("THU", "Thursday"),
            ("FRI", "Friday"),
            ("SAT", "Saturday"),
        ]
    )

    start_time = models.TimeField(
        null=True,
        blank=True
    )

    duration = models.IntegerField(default=1)
    is_published = models.BooleanField(default=False)

    def __str__(self):
        venue_name = self.venue.name if self.venue else "TBD"
        return f"{self.course.code} | {venue_name} ({self.day} {self.start_time})"


class GenerationJob(models.Model):
    class Status(models.TextChoices):
        QUEUED = 'QUEUED', 'Queued'
        RUNNING = 'RUNNING', 'Running'
        COMPLETED = 'COMPLETED', 'Completed'
        FAILED = 'FAILED', 'Failed'

    semester = models.ForeignKey(
        Semester,
        on_delete=models.CASCADE,
        related_name='generation_jobs'
    )

    requested_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True
    )

    status = models.CharField(
        max_length=12,
        choices=Status.choices,
        default=Status.QUEUED
    )

    metrics = models.JSONField(default=dict)
    parameters = models.JSONField(default=dict)
    error = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-id']
        constraints = [
            models.UniqueConstraint(
                fields=['semester'],
                condition=models.Q(
                    status__in=['QUEUED', 'RUNNING']
                ),
                name='unique_active_generation_per_semester'
            )
        ]
