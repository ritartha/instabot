"""
views.py – management dashboard for the instabot app.
All views require staff login (login_required + staff_member_required).
"""
from __future__ import annotations

import json

from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import BotSettingsForm, DiscordChannelForm, TrackedAccountForm
from .models import BotSettings, DiscordChannel, PostLog, TrackedAccount
from .tasks import poll_single_account


@staff_member_required
def dashboard(request):
    settings = BotSettings.get()
    accounts = TrackedAccount.objects.prefetch_related("discord_channels").order_by("username")
    channels = DiscordChannel.objects.all()
    recent_logs = PostLog.objects.select_related("account", "discord_channel").order_by("-detected_at")[:50]

    stats = {
        "total_accounts": accounts.count(),
        "active_accounts": accounts.filter(is_enabled=True).count(),
        "total_channels": channels.count(),
        "posts_sent": PostLog.objects.filter(status=PostLog.Status.SENT).count(),
        "posts_failed": PostLog.objects.filter(status=PostLog.Status.FAILED).count(),
    }

    return render(request, "instabot/dashboard.html", {
        "settings": settings,
        "accounts": accounts,
        "channels": channels,
        "recent_logs": recent_logs,
        "stats": stats,
    })


# ---------------------------------------------------------------------------
# Tracked Accounts
# ---------------------------------------------------------------------------

@staff_member_required
def account_add(request):
    form = TrackedAccountForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        account = form.save()
        messages.success(request, f"@{account.username} is now being tracked.")
        return redirect("instabot:dashboard")
    return render(request, "instabot/account_form.html", {"form": form, "title": "Add Account"})


@staff_member_required
def account_edit(request, pk):
    account = get_object_or_404(TrackedAccount, pk=pk)
    form = TrackedAccountForm(request.POST or None, instance=account)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, f"@{account.username} updated.")
        return redirect("instabot:dashboard")
    return render(request, "instabot/account_form.html", {"form": form, "title": f"Edit @{account.username}"})


@staff_member_required
@require_POST
def account_delete(request, pk):
    account = get_object_or_404(TrackedAccount, pk=pk)
    username = account.username
    account.delete()
    messages.success(request, f"@{username} removed.")
    return redirect("instabot:dashboard")


@staff_member_required
@require_POST
def account_toggle(request, pk):
    account = get_object_or_404(TrackedAccount, pk=pk)
    account.is_enabled = not account.is_enabled
    account.save(update_fields=["is_enabled"])
    state = "enabled" if account.is_enabled else "disabled"
    messages.success(request, f"@{account.username} {state}.")
    return redirect("instabot:dashboard")


@staff_member_required
@require_POST
def account_check_now(request, pk):
    """Enqueue an immediate check for one account via Celery."""
    account = get_object_or_404(TrackedAccount, pk=pk)
    poll_single_account.delay(account.pk)
    messages.success(request, f"Check queued for @{account.username}. Results will appear in the log shortly.")
    return redirect("instabot:dashboard")


# ---------------------------------------------------------------------------
# Discord Channels
# ---------------------------------------------------------------------------

@staff_member_required
def channel_add(request):
    form = DiscordChannelForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        channel = form.save()
        messages.success(request, f"Channel '{channel.name}' added.")
        return redirect("instabot:dashboard")
    return render(request, "instabot/channel_form.html", {"form": form, "title": "Add Discord Channel"})


@staff_member_required
def channel_edit(request, pk):
    channel = get_object_or_404(DiscordChannel, pk=pk)
    form = DiscordChannelForm(request.POST or None, instance=channel)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, f"Channel '{channel.name}' updated.")
        return redirect("instabot:dashboard")
    return render(request, "instabot/channel_form.html", {"form": form, "title": f"Edit {channel.name}"})


@staff_member_required
@require_POST
def channel_delete(request, pk):
    channel = get_object_or_404(DiscordChannel, pk=pk)
    name = channel.name
    channel.delete()
    messages.success(request, f"Channel '{name}' removed.")
    return redirect("instabot:dashboard")


# ---------------------------------------------------------------------------
# Bot Settings
# ---------------------------------------------------------------------------

@staff_member_required
def settings_edit(request):
    settings = BotSettings.get()
    form = BotSettingsForm(request.POST or None, instance=settings)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Settings saved.")
        return redirect("instabot:dashboard")
    return render(request, "instabot/settings_form.html", {"form": form})


@staff_member_required
@require_POST
def bot_toggle(request):
    settings = BotSettings.get()
    settings.bot_enabled = not settings.bot_enabled
    settings.save(update_fields=["bot_enabled"])
    state = "enabled" if settings.bot_enabled else "disabled"
    messages.success(request, f"Bot {state}.")
    return redirect("instabot:dashboard")


# ---------------------------------------------------------------------------
# AJAX endpoints
# ---------------------------------------------------------------------------

@staff_member_required
def logs_json(request):
    """Return recent logs as JSON for live-refresh."""
    logs = (
        PostLog.objects.select_related("account", "discord_channel")
        .order_by("-detected_at")[:100]
    )
    data = [
        {
            "id": l.pk,
            "account": l.account.username,
            "shortcode": l.shortcode,
            "post_url": l.post_url,
            "channel": l.discord_channel.name if l.discord_channel else "—",
            "status": l.status,
            "detected_at": l.detected_at.strftime("%Y-%m-%d %H:%M"),
            "sent_at": l.sent_at.strftime("%Y-%m-%d %H:%M") if l.sent_at else None,
            "error": l.error_message,
        }
        for l in logs
    ]
    return JsonResponse({"logs": data})
