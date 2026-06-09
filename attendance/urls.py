from django.urls import path
from . import views

urlpatterns = [
    path('', views.landing_page, name='landing_page'),
    path('register/', views.register_student, name='register_student'),
    path('mark-attendance/', views.mark_attendance, name='mark_attendance'),
    path('dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('reports/', views.attendance_report, name='attendance_report'),
    path('login/', views.admin_login, name='admin_login'),
    path('logout/', views.admin_logout, name='admin_logout'),
]
