# InstaRelay – Django App Setup Guide

## 1. Copy the app into your project

```
your_project/
├── manage.py
├── your_project/
│   ├── settings.py
│   ├── urls.py
│   └── celery.py        ← create this (see step 4)
└── instabot/            ← drop this folder here
    ├── apps.py
    ├── models.py
    ├── views.py
    ├── urls.py
    ├── forms.py
    ├── services.py
    ├── tasks.py
    ├── admin.py
    └── templates/
        └── instabot/
            ├── dashboard.html
            ├── account_form.html
            ├── channel_form.html
            └── settings_form.html
```

## 2. Add to requirements.txt

```
instaloader>=4.10
requests>=2.31
celery>=5.3
celery[redis]>=5.3
django-celery-beat>=2.6
redis>=5.0
```

## 3. Update settings.py

```python
INSTALLED_APPS = [
    # ... existing apps ...
    'django_celery_beat',
    'instabot',
]

# Celery (Railway provides REDIS_URL automatically)
import os
CELERY_BROKER_URL = os.environ.get('REDIS_URL', 'redis://localhost:6379/0')
CELERY_RESULT_BACKEND = CELERY_BROKER_URL
CELERY_BEAT_SCHEDULER = 'django_celery_beat.schedulers:DatabaseScheduler'
CELERY_TIMEZONE = TIME_ZONE
```

## 4. Create your_project/celery.py

```python
import os
from celery import Celery

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'your_project.settings')

app = Celery('your_project')
app.config_from_object('django.conf:settings', namespace='CELERY')
app.autodiscover_tasks()
```

Update your_project/__init__.py:
```python
from .celery import app as celery_app
__all__ = ('celery_app',)
```

## 5. Register URL routes

In your_project/urls.py:
```python
from django.urls import path, include

urlpatterns = [
    # ... existing ...
    path('instabot/', include('instabot.urls')),
]
```

## 6. Run migrations

```bash
python manage.py makemigrations instabot
python manage.py migrate
```

## 7. Set up the periodic task in Django Admin

1. Go to /admin/ → Periodic Tasks → Add
2. Name: "Poll Instagram accounts"
3. Task: `instabot.tasks.poll_all_accounts`
4. Schedule: Interval → every 15 minutes (or match your BotSettings)

## 8. Railway setup

### Web service (existing)
Start command stays the same (gunicorn, etc.)

### Add a Worker service in Railway
- Same repo, same environment variables
- Start command:
  ```
  celery -A your_project worker --beat --loglevel=info --concurrency=2
  ```

### Add Redis service in Railway
- Add a Redis plugin → Railway auto-sets REDIS_URL

## 9. Instagram session (recommended)

For more reliable scraping, log in once locally:
```bash
pip install instaloader
instaloader --login=your_bot_instagram_username
```
This creates a session file. Upload it to Railway via a volume or environment variable.
Then set `instaloader_session_user` in the Bot Settings page.

## 10. Get a Discord Webhook URL

1. Open Discord → your server → channel settings
2. Integrations → Webhooks → New Webhook
3. Copy the URL
4. Paste it into InstaRelay under "Add Discord Channel"

---

## Dashboard URL

```
https://your-railway-app.railway.app/instabot/
```

Only Django staff users can access it (is_staff=True).
