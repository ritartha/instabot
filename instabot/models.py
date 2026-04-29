from django.db import models
from django.utils import timezone


class DiscordChannel(models.Model):
    """A Discord webhook destination."""
    name = models.CharField(max_length=100, help_text="Friendly label, e.g. '#announcements'")
    webhook_url = models.URLField(unique=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

    class Meta:
        ordering = ["name"]


class TrackedAccount(models.Model):
    """An Instagram account being monitored."""
    username = models.CharField(max_length=100, unique=True)
    display_name = models.CharField(max_length=200, blank=True)
    profile_pic_url = models.URLField(blank=True)
    is_enabled = models.BooleanField(default=True)
    discord_channels = models.ManyToManyField(
        DiscordChannel,
        related_name="tracked_accounts",
        blank=True,
        help_text="Post new content to these channels",
    )
    last_checked_at = models.DateTimeField(null=True, blank=True)
    last_post_shortcode = models.CharField(
        max_length=100, blank=True,
        help_text="Shortcode of the most recent post we've seen"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"@{self.username}"

    class Meta:
        ordering = ["username"]


class PostLog(models.Model):
    """Record of every Instagram post we've detected and relayed."""

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        SENT = "sent", "Sent"
        FAILED = "failed", "Failed"
        SKIPPED = "skipped", "Skipped"

    account = models.ForeignKey(
        TrackedAccount, on_delete=models.CASCADE, related_name="post_logs"
    )
    shortcode = models.CharField(max_length=100)
    post_url = models.URLField()
    caption = models.TextField(blank=True)
    media_url = models.URLField(blank=True, help_text="Direct image/video URL")
    is_video = models.BooleanField(default=False)
    detected_at = models.DateTimeField(default=timezone.now)
    discord_channel = models.ForeignKey(
        DiscordChannel, on_delete=models.SET_NULL, null=True, blank=True
    )
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.PENDING
    )
    error_message = models.TextField(blank=True)
    sent_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-detected_at"]
        unique_together = [("account", "shortcode", "discord_channel")]

    def __str__(self):
        return f"{self.account.username} / {self.shortcode} → {self.status}"


class BotSettings(models.Model):
    """Singleton table for global bot configuration."""
    bot_enabled = models.BooleanField(default=True)
    poll_interval_minutes = models.PositiveIntegerField(
        default=15,
        help_text="How often (in minutes) to check for new posts automatically",
    )
    instaloader_session_user = models.CharField(
        max_length=100, blank=True,
        help_text="Instagram username used for the instaloader session (optional but recommended)"
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Bot Settings"
        verbose_name_plural = "Bot Settings"

    def save(self, *args, **kwargs):
        self.pk = 1  # enforce singleton
        super().save(*args, **kwargs)

    @classmethod
    def get(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj

    def __str__(self):
        return "Bot Settings"
