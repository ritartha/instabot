"""
tasks.py – Celery tasks for the instabot app.

Required additions to your project:
  pip install celery celery[redis] django-celery-beat

In settings.py add:
  INSTALLED_APPS += ['django_celery_beat']
  CELERY_BROKER_URL = env('REDIS_URL')  # Railway provides REDIS_URL
  CELERY_RESULT_BACKEND = env('REDIS_URL')
  CELERY_BEAT_SCHEDULER = 'django_celery_beat.schedulers:DatabaseScheduler'

In your project's celery.py:
  from celery import Celery
  app = Celery('yourproject')
  app.config_from_object('django.conf:settings', namespace='CELERY')
  app.autodiscover_tasks()

Railway: add a second service with start command:
  celery -A yourproject worker --beat --loglevel=info
"""
import logging

from celery import shared_task

from .models import BotSettings, TrackedAccount
from .services import check_account, check_all_accounts

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=2, default_retry_delay=60)
def poll_all_accounts(self):
    """
    Periodic task: check every enabled account for new posts.
    Scheduled dynamically based on BotSettings.poll_interval_minutes.
    """
    try:
        results = check_all_accounts()
        logger.info("poll_all_accounts complete: %s", results)
        return results
    except Exception as exc:
        logger.error("poll_all_accounts failed: %s", exc)
        raise self.retry(exc=exc)


@shared_task(bind=True, max_retries=2, default_retry_delay=30)
def poll_single_account(self, account_id: int):
    """
    On-demand task: check one specific account (triggered from the web UI).
    """
    try:
        account = TrackedAccount.objects.get(pk=account_id)
        logs = check_account(account)
        return {"account": account.username, "new_posts": len(logs)}
    except TrackedAccount.DoesNotExist:
        logger.error("TrackedAccount pk=%s not found", account_id)
        return {"error": "Account not found"}
    except Exception as exc:
        logger.error("poll_single_account(%s) failed: %s", account_id, exc)
        raise self.retry(exc=exc)
