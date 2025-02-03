"""
Audit tasks for cleanup and maintenance.
"""
from celery import shared_task
from django.utils import timezone
from datetime import timedelta
import structlog

from .models import AuditLog

logger = structlog.get_logger(__name__)


@shared_task(bind=True)
def cleanup_old_audit_logs(self, retention_days=2555):  # 7 years for HIPAA compliance
    """Clean up old audit logs based on retention policy."""
    try:
        cutoff_date = timezone.now() - timedelta(days=retention_days)
        
        # Count logs to be deleted
        old_logs = AuditLog.objects.filter(timestamp__lt=cutoff_date)
        count = old_logs.count()
        
        if count > 0:
            # Delete old logs
            old_logs.delete()
            
            logger.info("Cleaned up old audit logs", 
                       count=count, 
                       retention_days=retention_days)
        else:
            logger.info("No old audit logs to clean up", 
                       retention_days=retention_days)
        
        return {'cleaned_count': count}
        
    except Exception as e:
        logger.error("Failed to cleanup old audit logs", error=str(e))
        raise


@shared_task(bind=True)
def generate_audit_report(self, start_date, end_date, user_id=None):
    """Generate audit report for a specific date range."""
    try:
        from datetime import datetime
        
        start_dt = datetime.fromisoformat(start_date)
        end_dt = datetime.fromisoformat(end_date)
        
        # Build query
        query = AuditLog.objects.filter(timestamp__range=[start_dt, end_dt])
        if user_id:
            query = query.filter(user_id=user_id)
        
        # Generate statistics
        total_logs = query.count()
        unique_users = query.values('user').distinct().count()
        actions = list(query.values('action').annotate(count=models.Count('id')).order_by('-count'))
        resource_types = list(query.values('resource_type').annotate(count=models.Count('id')).order_by('-count'))
        
        report = {
            'date_range': {
                'start': start_date,
                'end': end_date
            },
            'total_logs': total_logs,
            'unique_users': unique_users,
            'actions': actions,
            'resource_types': resource_types,
            'generated_at': timezone.now().isoformat()
        }
        
        logger.info("Generated audit report", 
                   total_logs=total_logs,
                   date_range=f"{start_date} to {end_date}")
        
        return report
        
    except Exception as e:
        logger.error("Failed to generate audit report", error=str(e))
        raise
