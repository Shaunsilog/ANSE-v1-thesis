from django.urls import path

from . import views

urlpatterns = [
    path('register/', views.register, name='register'),
    path('verify-email/', views.verify_email, name='verify-email'),
    path('resend-verification/', views.resend_verification, name='resend-verification'),
    path('login/', views.login, name='login'),
    path('logout/', views.logout, name='logout'),
    path('refresh/', views.refresh_session, name='refresh'),
    path('me/', views.me, name='me'),
    path('google/', views.google_sign_in, name='google-sign-in'),
]
