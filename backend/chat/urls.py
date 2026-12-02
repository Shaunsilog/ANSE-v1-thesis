"""
ANSE Chat — URL Configuration
Routes for the chat API endpoint.
"""

from django.urls import path
from . import views

urlpatterns = [
    path("", views.chat, name="chat"),
]
