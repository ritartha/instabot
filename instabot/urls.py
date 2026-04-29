from django.urls import path
from . import views

app_name = "instabot"

urlpatterns = [
    # Dashboard
    path("", views.dashboard, name="dashboard"),

    # Accounts
    path("accounts/add/", views.account_add, name="account_add"),
    path("accounts/<int:pk>/edit/", views.account_edit, name="account_edit"),
    path("accounts/<int:pk>/delete/", views.account_delete, name="account_delete"),
    path("accounts/<int:pk>/toggle/", views.account_toggle, name="account_toggle"),
    path("accounts/<int:pk>/check/", views.account_check_now, name="account_check_now"),

    # Discord Channels
    path("channels/add/", views.channel_add, name="channel_add"),
    path("channels/<int:pk>/edit/", views.channel_edit, name="channel_edit"),
    path("channels/<int:pk>/delete/", views.channel_delete, name="channel_delete"),

    # Settings
    path("settings/", views.settings_edit, name="settings_edit"),
    path("settings/toggle/", views.bot_toggle, name="bot_toggle"),

    # AJAX
    path("api/logs/", views.logs_json, name="logs_json"),
]
