from django.urls import path

from . import views

urlpatterns = [
    path('subjects/<str:link_id>/', views.save_subject, name='save-subject'),
]
