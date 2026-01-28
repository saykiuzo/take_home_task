"""
URL configuration for degree_days app.
"""
from django.urls import path
from .views import degree_days_view

urlpatterns = [
    path('', degree_days_view, name='degree-days'),
]
