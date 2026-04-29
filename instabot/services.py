"""
services.py – core logic for fetching Instagram posts and posting to Discord.

Dependencies (add to requirements.txt):
    instaloader
    requests
"""
from __future__ import annotations

import logging
import textwrap
from datetime import datetime
from typing import Generator

import instaloader
import requests
from django.utils import timezone

from .models import BotSettings, DiscordChannel, PostLog, TrackedAccount

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Instaloader helpers
# ---------------------------------------------------------------------------

_loader: instaloader.Instaloader | None = None


def _get_loader() -> instaloader.Instaloader:
    """Return a cached Instaloader instance, optionally loading a session."""
    global _loader
    if _loader is None:
        _loader = instaloader.Instaloader(
            download_pictures=False,
            download_videos=False,
            download_video_thumbnails=False,
            download_geotags=False,
            download_comments=False,
            save_metadata=False,
            compress_json=False,
            quiet=True,
        )
        settings = BotSettings.get()
        if settings.instaloader_session_user:
            try:
                _loader.load_session_from_file(settings.instaloader_session_user)
                logger.info("Loaded instaloader session for %s", settings.instaloader_session_user)
            except FileNotFoundError:
                logger.warning(
                    "No session file found for %s – running anonymously.",
                    settings.instaloader_session_user,
                )
    return _loader


def fetch_latest_posts(
    username: str, max_posts: int = 5
) -> Generator[dict, None, None]:
    """
    Yield dicts describing the most recent posts for *username*.

    Each dict has:
        shortcode, post_url, caption, media_url, is_video, timestamp
    """
    loader = _get_loader()
    try:
        profile = instaloader.Profile.from_username(loader.context, username)
    except instaloader.exceptions.ProfileNotExistsException:
        logger.error("Instagram profile @%s not found.", username)
        return
    except Exception as exc:
        logger.error("Error loading profile @%s: %s", username, exc)
        return

    count = 0
    for post in profile.get_posts():
        if count >= max_posts:
            break
        try:
            media_url = ""
            if post.is_video:
                media_url = post.video_url or ""
            else:
                media_url = post.url or ""

            yield {
                "shortcode": post.shortcode,
                "post_url": f"https://www.instagram.com/p/{post.shortcode}/",
                "caption": post.caption or "",
                "media_url": media_url,
                "is_video": post.is_video,
                "timestamp": post.date_utc,
            }
        except Exception as exc:
            logger.warning("Skipping post %s: %s", post.shortcode, exc)
        count += 1


# ---------------------------------------------------------------------------
# Discord posting
# ---------------------------------------------------------------------------

def _truncate(text: str, limit: int = 500) -> str:
    return textwrap.shorten(text, width=limit, placeholder="…") if text else ""


def send_to_discord(channel: DiscordChannel, account: TrackedAccount, post: dict) -> bool:
    """
    Send an Instagram post embed to a Discord webhook.
    Returns True on success.
    """
    caption_preview = _truncate(post["caption"], 400)
    post_url = post["post_url"]
    media_url = post.get("media_url", "")

    embed = {
        "author": {
            "name": f"@{account.username}",
            "url": f"https://www.instagram.com/{account.username}/",
            "icon_url": account.profile_pic_url or None,
        },
        "description": caption_preview or "*No caption*",
        "url": post_url,
        "color": 0xE1306C,  # Instagram pink
        "footer": {"text": "Instagram → Discord"},
        "timestamp": post["timestamp"].isoformat() if isinstance(post["timestamp"], datetime) else None,
    }

    # Attach image thumbnail (videos show thumbnail only)
    if media_url and not post.get("is_video"):
        embed["image"] = {"url": media_url}

    payload = {
        "username": f"Instagram • @{account.username}",
        "embeds": [embed],
    }

    # Also include a plain link so Discord auto-embeds video if possible
    if post.get("is_video") and media_url:
        payload["content"] = f"📹 New video from @{account.username}: {post_url}"

    try:
        resp = requests.post(channel.webhook_url, json=payload, timeout=10)
        resp.raise_for_status()
        return True
    except requests.RequestException as exc:
        logger.error("Discord webhook error for channel %s: %s", channel.name, exc)
        return False


# ---------------------------------------------------------------------------
# Orchestration
# ---------------------------------------------------------------------------

def check_account(account: TrackedAccount) -> list[PostLog]:
    """
    Fetch new posts for *account* and relay them to all configured channels.
    Returns a list of PostLog objects created.
    """
    if not account.is_enabled:
        logger.debug("Account @%s is disabled, skipping.", account.username)
        return []

    channels = list(account.discord_channels.filter(is_active=True))
    if not channels:
        logger.warning("@%s has no active Discord channels configured.", account.username)
        account.last_checked_at = timezone.now()
        account.save(update_fields=["last_checked_at"])
        return []

    logs: list[PostLog] = []
    seen_shortcodes = set(
        PostLog.objects.filter(account=account).values_list("shortcode", flat=True)
    )

    new_posts = []
    for post_data in fetch_latest_posts(account.username, max_posts=10):
        if post_data["shortcode"] not in seen_shortcodes:
            new_posts.append(post_data)

    # Send oldest-first so Discord channel shows chronological order
    for post_data in reversed(new_posts):
        for channel in channels:
            log, created = PostLog.objects.get_or_create(
                account=account,
                shortcode=post_data["shortcode"],
                discord_channel=channel,
                defaults={
                    "post_url": post_data["post_url"],
                    "caption": post_data["caption"],
                    "media_url": post_data["media_url"],
                    "is_video": post_data["is_video"],
                    "status": PostLog.Status.PENDING,
                },
            )
            if not created:
                continue  # already processed

            success = send_to_discord(channel, account, post_data)
            if success:
                log.status = PostLog.Status.SENT
                log.sent_at = timezone.now()
            else:
                log.status = PostLog.Status.FAILED
                log.error_message = "Webhook request failed"
            log.save(update_fields=["status", "sent_at", "error_message"])
            logs.append(log)

    account.last_checked_at = timezone.now()
    if new_posts:
        account.last_post_shortcode = new_posts[0]["shortcode"]
    account.save(update_fields=["last_checked_at", "last_post_shortcode"])

    logger.info(
        "@%s checked – %d new post(s), %d log(s) created.",
        account.username, len(new_posts), len(logs),
    )
    return logs


def check_all_accounts() -> dict:
    """Run check_account() for every enabled account. Called by the scheduler."""
    settings = BotSettings.get()
    if not settings.bot_enabled:
        logger.info("Bot is disabled globally, skipping poll.")
        return {"skipped": True}

    accounts = TrackedAccount.objects.filter(is_enabled=True)
    results = {}
    for account in accounts:
        logs = check_account(account)
        results[account.username] = len(logs)
    return results
