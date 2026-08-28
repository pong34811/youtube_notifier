"""
URL configuration for youtube_notifier project.
"""
from django.contrib import admin
from django.urls import path, include
from notifier_app import views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', views.home, name='home'),
    path('toggle-monitoring/', views.toggle_monitoring, name='toggle_monitoring'),
    path('trigger-check/', views.trigger_check, name='trigger_check'),
    path('youtube-api/', include('youtube_api.urls', namespace='youtube_api')),
]