"""
Celery configuration for telemedicine_emr project.
"""
import os
from celery import Celery

# Set the default Django settings module for the 'celery' program.
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'telemedicine_emr.settings')

app = Celery('telemedicine_emr')

# Using a string here means the worker doesn't have to serialize
# the configuration object to child processes.
app.config_from_object('django.conf:settings', namespace='CELERY')

# Load task modules from all registered Django apps.
app.autodiscover_tasks()

# Celery Beat schedule
app.conf.beat_schedule = {
    'sync-patients-from-emr': {
        'task': 'apps.fhir_integration.tasks.sync_patients_from_emr',
        'schedule': 300.0,  # Every 5 minutes
    },
    'sync-appointments-from-emr': {
        'task': 'apps.fhir_integration.tasks.sync_appointments_from_emr',
        'schedule': 180.0,  # Every 3 minutes
    },
    'sync-clinical-data-from-emr': {
        'task': 'apps.fhir_integration.tasks.sync_clinical_data_from_emr',
        'schedule': 600.0,  # Every 10 minutes
    },
    'send-appointment-reminders': {
        'task': 'apps.notifications.tasks.send_appointment_reminders',
        'schedule': 3600.0,  # Every hour
    },
    'cleanup-old-audit-logs': {
        'task': 'apps.audit.tasks.cleanup_old_audit_logs',
        'schedule': 86400.0,  # Daily
    },
}

app.conf.timezone = 'UTC'

@app.task(bind=True)
def debug_task(self):
    print(f'Request: {self.request!r}')
