from django.contrib import admin
from .models import BotSettings, DiscordChannel, PostLog, TrackedAccount


@admin.register(TrackedAccount)
class TrackedAccountAdmin(admin.ModelAdmin):
    list_display = ["username", "display_name", "is_enabled", "last_checked_at", "last_post_shortcode"]
    list_filter = ["is_enabled"]
    search_fields = ["username", "display_name"]
    filter_horizontal = ["discord_channels"]


@admin.register(DiscordChannel)
class DiscordChannelAdmin(admin.ModelAdmin):
    list_display = ["name", "is_active", "created_at"]
    list_filter = ["is_active"]


@admin.register(PostLog)
class PostLogAdmin(admin.ModelAdmin):
    list_display = ["account", "shortcode", "discord_channel", "status", "detected_at", "sent_at"]
    list_filter = ["status", "account", "discord_channel"]
    search_fields = ["shortcode", "caption"]
    readonly_fields = ["detected_at", "sent_at"]


@admin.register(BotSettings)
class BotSettingsAdmin(admin.ModelAdmin):
    def has_add_permission(self, request):
        return not BotSettings.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False
