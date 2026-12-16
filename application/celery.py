from os import environ

from celery import Celery

environ.setdefault("DJANGO_SETTINGS_MODULE", "application.settings")

app = Celery("application")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()
