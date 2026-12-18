from django.test import TestCase
from django.contrib.auth import get_user_model

from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from .models import Faculty, Department

User = get_user_model()


class AuthenticationSecurityTests(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.password = 'Jadwal!Secure2026'

        cls.faculty = Faculty.objects.create(
            name='Faculty of Science',
            code='SCI'
        )

        cls.department = Department.objects.create(
            name='Computer Science',
            code='CSC',
            faculty=cls.faculty
        )

        cls.student = User.objects.create_user(
            username='student01',
            email='STUDENT@example.com',
            phone='08012345678',
            password=cls.password,
            department=cls.department,
            first_name='Test',
            last_name='Student'
        )

        cls.admin = User.objects.create_superuser(
            username='rootadmin',
            password=cls.password
        )

    def setUp(self):
        self.client = APIClient()

    def login(self, identifier, password=None):
        return self.client.post(
            '/auth/login/',
            {
                'identifier': identifier,
                'password': password or self.password,
            },
            format='json'
        )

    def authenticated_client(self, user):
        client = APIClient()
        refresh = RefreshToken.for_user(user)

        client.credentials(
            HTTP_AUTHORIZATION=f'Bearer {refresh.access_token}'
        )

        return client

    def registration_data(self, **overrides):
        data = {
            'username': 'newstudent',
            'first_name': 'New',
            'last_name': 'Student',
            'email': 'new@example.com',
            'phone': '08123456789',
            'password': 'Another!Secure2026',
            'department': self.department.pk,
        }

        data.update(overrides)
        return data

    # User manager

    def test_manager_normalizes_identity_fields(self):
        self.assertEqual(
            self.student.email,
            'student@example.com'
        )

        self.assertEqual(
            self.student.phone,
            '+2348012345678'
        )

    def test_manager_defaults_to_student_role(self):
        self.assertEqual(self.student.role, 'STUDENT')
        self.assertFalse(self.student.is_staff)
        self.assertFalse(self.student.is_superuser)
        self.assertTrue(
            self.student.check_password(self.password)
        )

    def test_manager_creates_correct_superuser(self):
        self.assertEqual(self.admin.role, 'SUPER_ADMIN')
        self.assertTrue(self.admin.is_staff)
        self.assertTrue(self.admin.is_superuser)
        self.assertTrue(self.admin.is_active)

    # Alternative identifiers

    def test_username_identifier_login(self):
        response = self.login('student01')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['role'], 'STUDENT')

    def test_email_login_is_case_insensitive(self):
        response = self.login('STUDENT@EXAMPLE.COM')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.data['username'],
            'student01'
        )

    def test_verified_phone_login(self):
        self.student.is_phone_verified = True
        self.student.save()

        for identifier in (
            '08012345678',
            '+2348012345678'
        ):
            with self.subTest(identifier=identifier):
                response = self.login(identifier)
                self.assertEqual(response.status_code, 200)

    def test_unverified_phone_login_is_rejected(self):
        response = self.login('08012345678')
        self.assertEqual(response.status_code, 401)

    def test_phone_change_resets_verification(self):
        self.student.is_phone_verified = True
        self.student.save()

        self.student.phone = '08123456789'
        self.student.save()

        self.student.refresh_from_db()
        self.assertFalse(self.student.is_phone_verified)

    def test_inactive_user_cannot_login(self):
        self.student.is_active = False
        self.student.save()

        response = self.login('student01')
        self.assertEqual(response.status_code, 401)

    def test_ambiguous_identifier_is_rejected(self):
        User.objects.create_user(
            username='student@example.com',
            password=self.password
        )

        response = self.login('student@example.com')
        self.assertEqual(response.status_code, 401)

    # Registration

    def test_registration_creates_student(self):
        response = self.client.post(
            '/register/',
            self.registration_data(),
            format='json'
        )

        self.assertEqual(response.status_code, 201)

        user = User.objects.get(username='newstudent')

        self.assertEqual(user.role, 'STUDENT')
        self.assertEqual(user.department, self.department)
        self.assertTrue(
            user.check_password('Another!Secure2026')
        )

        self.assertFalse(user.is_phone_verified)

    def test_registration_rejects_duplicate_email(self):
        response = self.client.post(
            '/register/',
            self.registration_data(
                email='STUDENT@EXAMPLE.COM'
            ),
            format='json'
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn('email', response.data)

    def test_registration_rejects_duplicate_phone(self):
        response = self.client.post(
            '/register/',
            self.registration_data(
                phone='+2348012345678'
            ),
            format='json'
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn('phone', response.data)

    def test_registration_rejects_weak_password(self):
        response = self.client.post(
            '/register/',
            self.registration_data(password='12345678'),
            format='json'
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn('password', response.data)

    def test_registration_requires_department(self):
        data = self.registration_data()
        del data['department']

        response = self.client.post(
            '/register/', data, format='json'
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn('department', response.data)

    def test_registration_cannot_escalate_privileges(self):
        response = self.client.post(
            '/register/',
            self.registration_data(
                role='SUPER_ADMIN',
                is_staff=True,
                is_superuser=True,
                is_phone_verified=True
            ),
            format='json'
        )

        self.assertEqual(response.status_code, 201)

        user = User.objects.get(username='newstudent')

        self.assertEqual(user.role, 'STUDENT')
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)
        self.assertFalse(user.is_phone_verified)

    # JWT lifecycle

    def test_refresh_rotates_token(self):
        login = self.login('student01')
        original = login.data['refresh']

        response = self.client.post(
            '/auth/refresh/',
            {'refresh': original},
            format='json'
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn('access', response.data)
        self.assertIn('refresh', response.data)
        self.assertNotEqual(
            original,
            response.data['refresh']
        )

    def test_rotated_refresh_token_cannot_be_reused(self):
        login = self.login('student01')
        original = login.data['refresh']

        first = self.client.post(
            '/auth/refresh/',
            {'refresh': original},
            format='json'
        )

        self.assertEqual(first.status_code, 200)

        second = self.client.post(
            '/auth/refresh/',
            {'refresh': original},
            format='json'
        )

        self.assertEqual(second.status_code, 401)

    def test_logout_blacklists_refresh_token(self):
        login = self.login('student01')
        refresh = login.data['refresh']

        logout = self.client.post(
            '/auth/logout/',
            {'refresh': refresh},
            format='json'
        )

        self.assertEqual(logout.status_code, 200)

        response = self.client.post(
            '/auth/refresh/',
            {'refresh': refresh},
            format='json'
        )

        self.assertEqual(response.status_code, 401)

    def test_password_change_revokes_access_token(self):
        client = self.authenticated_client(self.student)

        self.student.set_password('Changed!Secure2026')
        self.student.save()

        response = client.get('/')
        self.assertEqual(response.status_code, 401)

    def test_inactive_user_existing_access_is_rejected(self):
        client = self.authenticated_client(self.student)

        self.student.is_active = False
        self.student.save()

        response = client.get('/')
        self.assertEqual(response.status_code, 401)

    # Administrative protection

    def test_admin_cannot_deactivate_own_account(self):
        client = self.authenticated_client(self.admin)

        response = client.patch(
            f'/users/{self.admin.pk}/',
            {'is_active': False},
            format='json'
        )

        self.assertEqual(response.status_code, 400)

        self.admin.refresh_from_db()
        self.assertTrue(self.admin.is_active)

    def test_admin_cannot_delete_own_account(self):
        client = self.authenticated_client(self.admin)

        response = client.delete(
            f'/users/{self.admin.pk}/'
        )

        self.assertEqual(response.status_code, 400)
        self.assertTrue(
            User.objects.filter(pk=self.admin.pk).exists()
        )

    def test_admin_cannot_demote_django_superuser(self):
        client = self.authenticated_client(self.admin)

        response = client.patch(
            f'/users/{self.admin.pk}/',
            {'role': 'TIMETABLE_OFFICER'},
            format='json'
        )

        self.assertEqual(response.status_code, 400)

    def test_student_cannot_access_user_management(self):
        client = self.authenticated_client(self.student)

        response = client.get('/users/')
        self.assertEqual(response.status_code, 403)
