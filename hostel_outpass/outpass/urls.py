from django.urls import path
from . import views

urlpatterns = [
    path('', views.home_login, name='login'),
    path('register/', views.register, name='register'),
    path('student/requests/', views.student_form, name='student_form'),
    path('admin/dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('delete/<int:student_id>/', views.delete_student, name='delete_student'),
    path('logout/', views.user_logout, name='logout'),
    path('stats/', views.stats_view, name='stats'),
    path('admin/requests/', views.admin_requests, name='admin_requests'),
    path('admin/update-request/<int:request_id>/<str:status>/', views.update_request_status, name='update_request_status'),
    path('student/status/', views.student_status, name='student_status'),

]
