from django.urls import path

from . import views

urlpatterns = [
    path('', views.student_portal_view, name='student_portal'),
    path('login/', views.student_login_view, name='student_login'),
    path('logout/', views.logout_view, name='logout'),
    path('api/state/', views.portal_state_api, name='portal_state_api'),
    path('admin-portal/login/', views.admin_login_view, name='admin_login'),
    path('admin-portal/', views.admin_dashboard_view, name='admin_dashboard'),
    path('admin-portal/students/create/', views.admin_create_student_view, name='admin_create_student'),
    path('admin-portal/students/<int:user_id>/', views.admin_student_detail_view, name='admin_student_detail'),
    path('admin-portal/students/<int:user_id>/toggle-active/', views.admin_toggle_student_active_view, name='admin_toggle_student_active'),
    path('admin-portal/students/<int:user_id>/reset-progress/', views.admin_reset_student_progress_view, name='admin_reset_student_progress'),
    path('admin-portal/students/<int:user_id>/lessons/lock/', views.admin_toggle_lesson_lock_view, name='admin_toggle_lesson_lock'),
    path('admin-portal/students/<int:user_id>/delete/', views.admin_delete_student_view, name='admin_delete_student'),
    path('admin-portal/lessons/', views.admin_lessons_view, name='admin_lessons'),
    path('admin-portal/lessons/<int:lesson_id>/', views.admin_lesson_detail_view, name='admin_lesson_detail'),
    path('admin-portal/lessons/<int:lesson_id>/questions/<int:question_id>/delete/', views.admin_delete_question_view, name='admin_delete_question'),
]
