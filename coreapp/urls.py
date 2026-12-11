from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('login/', auth_views.LoginView.as_view(template_name='login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(next_page='home'), name='logout'),
    path('api/course-stat/', views.course_stat_api, name='course_stat_api'),

    # P10: halaman Courses HTML (search/sort/pagination) + perbaikan nav
    path('courses/', views.courses_list, name='courses_list'),
    path('users/', views.users_list, name='users_list'),
    path('dosen/', views.dosen_list, name='dosen_list'),
    path('statistik/', views.user_statistik, name='user_statistik'),

    path('course/<int:id>/', views.course_detail, name='course_detail'),
    path('course/<int:id>/enroll/', views.enroll_course, name='enroll_course'),
    path('course/<int:id>/comment/', views.add_comment, name='add_comment'),
    
    # Rute baru buat form upload materi dosen
    path('course/<int:id>/add-materi/', views.add_materi, name='add_materi'),
]