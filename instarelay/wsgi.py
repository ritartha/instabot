"""
WSGI config for InstaRelay project.
"""
import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "instarelay.settings")

application = get_wsgi_application()
