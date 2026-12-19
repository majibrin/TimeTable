from django.urls import path

from . import views, user_views
from .generation_views import (
    GenerationStartView,
    GenerationStatusView,
    LatestGenerationView,
)
from .auth_views import (
    ProfileView,
    LoginView,
    RegisterView,
    RefreshView,
    LogoutView,
)


urlpatterns = [
    # Authentication
    path('', ProfileView.as_view(), name='profile'),
    path('auth/login/', LoginView.as_view(), name='login'),
    path('auth/refresh/', RefreshView.as_view(), name='refresh'),
    path('auth/logout/', LogoutView.as_view(), name='logout'),
    path('register/', RegisterView.as_view(), name='register'),

    # User management
    path('users/', user_views.UserListCreateView.as_view()),
    path('users/<int:pk>/', user_views.UserDetailView.as_view()),

    # Academic structure
    path('faculties/', views.FacultyListCreateView.as_view()),
    path('departments/', views.DepartmentListCreateView.as_view()),
    path('departments/<int:pk>/', views.DepartmentDetailView.as_view()),
    path('cohorts/', views.LevelCohortListCreateView.as_view()),
    path('cohorts/<int:pk>/', views.LevelCohortDetailView.as_view()),

    # Student groups
    path('groups/', views.StudentGroupListCreateView.as_view()),
    path('groups/<int:pk>/', views.StudentGroupDetailView.as_view()),

    # Venues
    path('venues/', views.VenueListCreateView.as_view()),
    path('venues/<int:pk>/', views.VenueDetailView.as_view()),
    path('venues/<int:pk>/review/', views.review_venue),

    # Courses
    path('courses/', views.CourseListCreateView.as_view()),
    path('courses/<int:pk>/', views.CourseDetailView.as_view()),
    path('courses/<int:pk>/review/', views.review_course),

    # Scheduling
    path('slots/', views.SessionSlotListCreateView.as_view()),
    path('sessions/', views.session_list),
    path('timeslots/', views.timeslot_list),
    path('constraints/', views.constraint_list),
    path('constraints/<int:pk>/', views.update_constraint),
    path('generate/', GenerationStartView.as_view()),
    path('generate/latest/', LatestGenerationView.as_view()),
    path('generate/<int:pk>/', GenerationStatusView.as_view()),
    path('publish/', views.publish_timetable),

    # CSV imports
    path('import/courses/', views.import_courses_csv),
    path('import/venues/', views.import_venues_csv),
    path('import/departments/', views.import_departments_csv),
    path('import/cohorts/', views.import_cohorts_csv),
    path('import/groups/', views.import_student_groups_csv),
    path('import/faculties/', views.import_faculties_csv),
]
