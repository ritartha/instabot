"""
URL configuration for the InstaRelay project.
"""
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("instabot/", include("instabot.urls")),
]
