"""
Notification tasks for sending notifications.
"""
from celery import shared_task
from django.utils import timezone
from datetime import datetime, timedelta
import structlog

from .models import Notification, NotificationQueue, NotificationLog
from .services import NotificationService

logger = structlog.get_logger(__name__)


@shared_task(bind=True, max_retries=3)
def send_notification_task(self, notification_id):
    """Send a single notification."""
    try:
        notification = Notification.objects.get(id=notification_id)
        
        # Create queue entry if it doesn't exist
        queue_entry, created = NotificationQueue.objects.get_or_create(
            notification=notification,
            defaults={
                'scheduled_for': notification.scheduled_at or timezone.now(),
                'priority': notification.priority
            }
        )
        
        if not created and queue_entry.status == 'completed':
            logger.info("Notification already sent", notification_id=notification_id)
            return {'status': 'already_sent'}
        
        # Update queue entry status
        queue_entry.status = 'processing'
        queue_entry.processing_started_at = timezone.now()
        queue_entry.worker_id = self.request.id
        queue_entry.save()
        
        # Send notification
        service = NotificationService()
        result = service.send_notification(notification)
        
        # Update notification status
        if result['success']:
            notification.status = 'sent'
            notification.sent_at = timezone.now()
            queue_entry.status = 'completed'
            queue_entry.processing_completed_at = timezone.now()
            
            logger.info("Notification sent successfully", 
                       notification_id=notification_id,
                       channel=notification.channel)
        else:
            notification.status = 'failed'
            notification.error_message = result['error']
            queue_entry.status = 'failed'
            queue_entry.error_message = result['error']
            
            logger.error("Notification failed", 
                        notification_id=notification_id,
                        error=result['error'])
        
        notification.save()
        queue_entry.save()
        
        # Create log entry
        NotificationLog.objects.create(
            notification=notification,
            status='sent' if result['success'] else 'failed',
            attempt_number=queue_entry.retry_count + 1,
            response_data=result.get('response_data', {}),
            error_message=result.get('error', '')
        )
        
        return {
            'status': 'sent' if result['success'] else 'failed',
            'notification_id': notification_id,
            'error': result.get('error')
        }
        
    except Notification.DoesNotExist:
        logger.error("Notification not found", notification_id=notification_id)
        return {'status': 'error', 'error': 'Notification not found'}
        
    except Exception as e:
        logger.error("Unexpected error sending notification", 
                    notification_id=notification_id, 
                    error=str(e))
        
        # Update queue entry
        try:
            queue_entry = NotificationQueue.objects.get(notification_id=notification_id)
            queue_entry.status = 'failed'
            queue_entry.error_message = str(e)
            queue_entry.retry_count += 1
            queue_entry.save()
        except NotificationQueue.DoesNotExist:
            pass
        
        raise self.retry(countdown=60, exc=e)


@shared_task(bind=True)
def send_appointment_reminders(self):
    """Send appointment reminders for upcoming appointments."""
    try:
        from apps.appointments.models import Appointment
        from apps.appointments.tasks import send_appointment_reminders as send_reminders_task
        
        # Trigger the appointment reminders task
        result = send_reminders_task.delay()
        
        logger.info("Appointment reminders task triggered", task_id=result.id)
        return {'status': 'triggered', 'task_id': result.id}
        
    except Exception as e:
        logger.error("Failed to trigger appointment reminders", error=str(e))
        raise


@shared_task(bind=True)
def process_notification_queue(self):
    """Process pending notifications in the queue."""
    try:
        # Get pending notifications
        pending_notifications = NotificationQueue.objects.filter(
            status='queued',
            scheduled_for__lte=timezone.now()
        ).order_by('priority', 'scheduled_for')[:100]  # Process up to 100 at a time
        
        processed_count = 0
        failed_count = 0
        
        for queue_entry in pending_notifications:
            try:
                # Send the notification
                task = send_notification_task.delay(queue_entry.notification.id)
                processed_count += 1
                
                logger.info("Queued notification for processing", 
                           notification_id=queue_entry.notification.id,
                           task_id=task.id)
                
            except Exception as e:
                failed_count += 1
                logger.error("Failed to queue notification", 
                           notification_id=queue_entry.notification.id,
                           error=str(e))
        
        logger.info("Notification queue processing completed", 
                   processed=processed_count,
                   failed=failed_count)
        
        return {
            'processed': processed_count,
            'failed': failed_count
        }
        
    except Exception as e:
        logger.error("Failed to process notification queue", error=str(e))
        raise


@shared_task(bind=True)
def cleanup_old_notifications(self, days_old=30):
    """Clean up old notifications and logs."""
    try:
        cutoff_date = timezone.now() - timedelta(days=days_old)
        
        # Clean up old sent notifications
        old_notifications = Notification.objects.filter(
            status__in=['sent', 'delivered'],
            sent_at__lt=cutoff_date
        )
        
        notification_count = old_notifications.count()
        old_notifications.delete()
        
        # Clean up old logs
        old_logs = NotificationLog.objects.filter(
            timestamp__lt=cutoff_date
        )
        
        log_count = old_logs.count()
        old_logs.delete()
        
        logger.info("Cleaned up old notifications", 
                   notifications=notification_count,
                   logs=log_count)
        
        return {
            'notifications_deleted': notification_count,
            'logs_deleted': log_count
        }
        
    except Exception as e:
        logger.error("Failed to cleanup old notifications", error=str(e))
        raise













