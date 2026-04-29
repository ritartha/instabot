"""
celery.py – Celery application entry point for InstaRelay.
"""
import os

from celery import Celery
from celery.schedules import crontab

# Tell Celery which Django settings module to use.
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "instarelay.settings")

app = Celery("instarelay")

# Read all CELERY_* keys from Django settings.
app.config_from_object("django.conf:settings", namespace="CELERY")

# Automatically discover tasks in every INSTALLED_APP's tasks.py.
app.autodiscover_tasks()


# ---------------------------------------------------------------------------
# Default beat schedule
# ---------------------------------------------------------------------------
# This schedule is a fallback. The recommended approach is to manage the
# periodic task via Django Admin → Periodic Tasks (django-celery-beat),
# which lets you change the interval without redeploying.
#
# If you prefer a hardcoded schedule, uncomment and adjust the block below:
#
# app.conf.beat_schedule = {
#     "poll-instagram-every-15-min": {
#         "task": "instabot.tasks.poll_all_accounts",
#         "schedule": crontab(minute="*/15"),
#         "options": {"expires": 60 * 14},  # drop if still queued after 14 min
#     },
# }


@app.task(bind=True, ignore_result=True)
def debug_task(self):
    """Utility task – prints the current request. Useful for smoke-testing."""
    print(f"Request: {self.request!r}")
