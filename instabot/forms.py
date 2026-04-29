from django import forms
from .models import BotSettings, DiscordChannel, TrackedAccount


class TrackedAccountForm(forms.ModelForm):
    class Meta:
        model = TrackedAccount
        fields = ["username", "display_name", "is_enabled", "discord_channels"]
        widgets = {
            "discord_channels": forms.CheckboxSelectMultiple(),
        }
        help_texts = {
            "username": "Instagram username without the @ symbol.",
        }

    def clean_username(self):
        return self.cleaned_data["username"].lstrip("@").strip()


class DiscordChannelForm(forms.ModelForm):
    class Meta:
        model = DiscordChannel
        fields = ["name", "webhook_url", "is_active"]
        help_texts = {
            "webhook_url": (
                "Discord → Server Settings → Integrations → Webhooks → New Webhook → Copy Webhook URL"
            ),
        }


class BotSettingsForm(forms.ModelForm):
    class Meta:
        model = BotSettings
        fields = ["bot_enabled", "poll_interval_minutes", "instaloader_session_user"]
        help_texts = {
            "poll_interval_minutes": "Minimum recommended: 10 minutes to avoid Instagram rate limits.",
            "instaloader_session_user": (
                "Optional. Log in via the instaloader CLI first: "
                "instaloader --login=YOUR_USERNAME"
            ),
        }
