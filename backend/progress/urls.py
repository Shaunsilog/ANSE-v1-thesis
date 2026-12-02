from django.urls import path

from . import views

urlpatterns = [
    path('session/', views.record_session, name='record-session'),
    path('stats/', views.stats, name='progress-stats'),
]
