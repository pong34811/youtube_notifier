"""
URL configuration for the youtube_api app.
"""
from django.urls import path
from . import views

app_name = 'youtube_api'

urlpatterns = [
    path('', views.APIKeyListView.as_view(), name='list'),
    path('add/', views.APIKeyCreateView.as_view(), name='add'),
    path('<int:pk>/edit/', views.APIKeyUpdateView.as_view(), name='edit'),
    path('<int:pk>/delete/', views.APIKeyDeleteView.as_view(), name='delete'),
    path('<int:pk>/rotate/', views.rotate_key_view, name='rotate'),
]
