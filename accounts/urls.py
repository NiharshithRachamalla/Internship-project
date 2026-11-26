# D:\indian_railway_project\accounts\urls.py

from django.urls import path
from . import views

app_name = 'accounts'

urlpatterns = [
    path('register/', views.register_view, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('my-bookings/', views.my_bookings, name='my_bookings'),
    path('verify-otp/<int:user_id>/', views.verify_otp_view, name='verify_otp'), # NEW: OTP verification page
    path('resend-otp/<int:user_id>/', views.resend_otp_view, name='resend_otp'), # NEW: Resend OTP
]

