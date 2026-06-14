import os
from celery import Celery
from decouple import config

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.development')

app = Celery('jaipur_leads')

app.config_from_object('django.conf:settings', namespace='CELERY')

app.autodiscover_tasks()

app.conf.update(
    broker_url=config('CELERY_BROKER_URL', default='redis://redis:6379/0'),
    result_backend=config('CELERY_RESULT_BACKEND', default='redis://redis:6379/0'),
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    timezone='Asia/Kolkata',
    enable_utc=True,
    task_track_started=True,
    task_time_limit=30 * 60,
    task_soft_time_limit=25 * 60,
    beat_schedule={
        'scrape-indiamart-daily': {
            'task': 'apps.scraper.tasks.scrape_directory_task',
            'schedule': 86400.0,
            'args': ('indiamart', [
                'handicraft manufacturer jaipur',
                'block print exporter jaipur',
                'blue pottery jaipur',
                'gemstone wholesaler jaipur',
                'carpet manufacturer jaipur',
                'textile exporter jaipur',
            ]),
        },
        'scrape-justdial-daily': {
            'task': 'apps.scraper.tasks.scrape_directory_task',
            'schedule': 86400.0,
            'args': ('justdial', [
                'handicraft manufacturers in jaipur',
                'handicraft exporters in jaipur',
                'handicraft wholesalers in jaipur',
            ]),
        },
    },
)
