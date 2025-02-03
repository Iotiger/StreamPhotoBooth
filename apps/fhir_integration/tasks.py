"""
Celery tasks for FHIR integration operations.
"""
from celery import shared_task
from django.utils import timezone
from datetime import datetime, timedelta
import structlog

from .models import FhirConnection, FhirResourceManager
from .fhir_client import FhirClientError

logger = structlog.get_logger(__name__)


@shared_task(bind=True, max_retries=3)
def sync_patients_from_emr(self, connection_id: int = None):
    """Sync patients from EMR to local database."""
    try:
        if connection_id:
            connections = FhirConnection.objects.filter(id=connection_id, is_auto_sync_enabled=True)
        else:
            connections = FhirConnection.objects.filter(is_auto_sync_enabled=True, status='active')
        
        total_processed = 0
        total_successful = 0
        total_failed = 0
        
        for connection in connections:
            try:
                logger.info("Starting patient sync", connection_id=connection.id)
                
                # Calculate last sync time
                last_sync = None
                if connection.last_sync_at:
                    last_sync = connection.last_sync_at
                elif connection.sync_frequency_minutes:
                    last_sync = timezone.now() - timedelta(minutes=connection.sync_frequency_minutes)
                
                # Sync patients
                manager = FhirResourceManager(connection)
                result = manager.sync_patients(last_sync)
                
                total_processed += result['processed']
                total_successful += result['successful']
                total_failed += result['failed']
                
                logger.info("Patient sync completed", 
                          connection_id=connection.id,
                          processed=result['processed'],
                          successful=result['successful'],
                          failed=result['failed'])
                
            except FhirClientError as e:
                logger.error("FHIR client error during patient sync", 
                           connection_id=connection.id, 
                           error=str(e))
                connection.status = 'error'
                connection.save()
                
            except Exception as e:
                logger.error("Unexpected error during patient sync", 
                           connection_id=connection.id, 
                           error=str(e))
        
        logger.info("All patient syncs completed", 
                   total_processed=total_processed,
                   total_successful=total_successful,
                   total_failed=total_failed)
        
        return {
            'total_processed': total_processed,
            'total_successful': total_successful,
            'total_failed': total_failed
        }
        
    except Exception as e:
        logger.error("Patient sync task failed", error=str(e))
        raise self.retry(countdown=60, exc=e)


@shared_task(bind=True, max_retries=3)
def sync_appointments_from_emr(self, connection_id: int = None):
    """Sync appointments from EMR to local database."""
    try:
        if connection_id:
            connections = FhirConnection.objects.filter(id=connection_id, is_auto_sync_enabled=True)
        else:
            connections = FhirConnection.objects.filter(is_auto_sync_enabled=True, status='active')
        
        total_processed = 0
        total_successful = 0
        total_failed = 0
        
        for connection in connections:
            try:
                logger.info("Starting appointment sync", connection_id=connection.id)
                
                # Calculate last sync time
                last_sync = None
                if connection.last_sync_at:
                    last_sync = connection.last_sync_at
                elif connection.sync_frequency_minutes:
                    last_sync = timezone.now() - timedelta(minutes=connection.sync_frequency_minutes)
                
                # Sync appointments
                manager = FhirResourceManager(connection)
                result = manager.sync_appointments(last_sync)
                
                total_processed += result['processed']
                total_successful += result['successful']
                total_failed += result['failed']
                
                logger.info("Appointment sync completed", 
                          connection_id=connection.id,
                          processed=result['processed'],
                          successful=result['successful'],
                          failed=result['failed'])
                
            except FhirClientError as e:
                logger.error("FHIR client error during appointment sync", 
                           connection_id=connection.id, 
                           error=str(e))
                connection.status = 'error'
                connection.save()
                
            except Exception as e:
                logger.error("Unexpected error during appointment sync", 
                           connection_id=connection.id, 
                           error=str(e))
        
        logger.info("All appointment syncs completed", 
                   total_processed=total_processed,
                   total_successful=total_successful,
                   total_failed=total_failed)
        
        return {
            'total_processed': total_processed,
            'total_successful': total_successful,
            'total_failed': total_failed
        }
        
    except Exception as e:
        logger.error("Appointment sync task failed", error=str(e))
        raise self.retry(countdown=60, exc=e)


@shared_task(bind=True, max_retries=3)
def sync_clinical_data_from_emr(self, connection_id: int = None):
    """Sync clinical data (observations, diagnostic reports) from EMR."""
    try:
        if connection_id:
            connections = FhirConnection.objects.filter(id=connection_id, is_auto_sync_enabled=True)
        else:
            connections = FhirConnection.objects.filter(is_auto_sync_enabled=True, status='active')
        
        total_processed = 0
        total_successful = 0
        total_failed = 0
        
        for connection in connections:
            try:
                logger.info("Starting clinical data sync", connection_id=connection.id)
                
                # Calculate last sync time
                last_sync = None
                if connection.last_sync_at:
                    last_sync = connection.last_sync_at
                elif connection.sync_frequency_minutes:
                    last_sync = timezone.now() - timedelta(minutes=connection.sync_frequency_minutes)
                
                # Sync observations
                manager = FhirResourceManager(connection)
                observations = manager.client.get_observations({
                    '_lastUpdated': f"gt{last_sync.isoformat()}" if last_sync else None
                })
                
                # Sync diagnostic reports
                diagnostic_reports = manager.client.get_diagnostic_reports({
                    '_lastUpdated': f"gt{last_sync.isoformat()}" if last_sync else None
                })
                
                # Process observations
                for obs_data in observations:
                    total_processed += 1
                    try:
                        obs_id = obs_data['id']
                        last_updated = obs_data.get('meta', {}).get('lastUpdated')
                        
                        if last_updated:
                            last_updated = datetime.fromisoformat(last_updated.replace('Z', '+00:00'))
                        else:
                            last_updated = timezone.now()
                        
                        from .models import FhirResource
                        fhir_resource, created = FhirResource.objects.update_or_create(
                            resource_type='Observation',
                            resource_id=obs_id,
                            defaults={
                                'version_id': obs_data.get('meta', {}).get('versionId', '1'),
                                'last_updated': last_updated,
                                'raw_data': obs_data,
                                'is_active': True
                            }
                        )
                        
                        total_successful += 1
                        
                    except Exception as e:
                        total_failed += 1
                        logger.error("Failed to sync observation", 
                                   observation_id=obs_data.get('id'), 
                                   error=str(e))
                
                # Process diagnostic reports
                for report_data in diagnostic_reports:
                    total_processed += 1
                    try:
                        report_id = report_data['id']
                        last_updated = report_data.get('meta', {}).get('lastUpdated')
                        
                        if last_updated:
                            last_updated = datetime.fromisoformat(last_updated.replace('Z', '+00:00'))
                        else:
                            last_updated = timezone.now()
                        
                        from .models import FhirResource
                        fhir_resource, created = FhirResource.objects.update_or_create(
                            resource_type='DiagnosticReport',
                            resource_id=report_id,
                            defaults={
                                'version_id': report_data.get('meta', {}).get('versionId', '1'),
                                'last_updated': last_updated,
                                'raw_data': report_data,
                                'is_active': True
                            }
                        )
                        
                        total_successful += 1
                        
                    except Exception as e:
                        total_failed += 1
                        logger.error("Failed to sync diagnostic report", 
                                   report_id=report_data.get('id'), 
                                   error=str(e))
                
                logger.info("Clinical data sync completed", 
                          connection_id=connection.id,
                          processed=total_processed,
                          successful=total_successful,
                          failed=total_failed)
                
            except FhirClientError as e:
                logger.error("FHIR client error during clinical data sync", 
                           connection_id=connection.id, 
                           error=str(e))
                connection.status = 'error'
                connection.save()
                
            except Exception as e:
                logger.error("Unexpected error during clinical data sync", 
                           connection_id=connection.id, 
                           error=str(e))
        
        logger.info("All clinical data syncs completed", 
                   total_processed=total_processed,
                   total_successful=total_successful,
                   total_failed=total_failed)
        
        return {
            'total_processed': total_processed,
            'total_successful': total_successful,
            'total_failed': total_failed
        }
        
    except Exception as e:
        logger.error("Clinical data sync task failed", error=str(e))
        raise self.retry(countdown=60, exc=e)


@shared_task(bind=True, max_retries=3)
def test_fhir_connection(self, connection_id: int):
    """Test FHIR connection and update status."""
    try:
        connection = FhirConnection.objects.get(id=connection_id)
        
        from .fhir_client import FhirClient
        client = FhirClient(connection)
        
        if client.test_connection():
            connection.status = 'active'
            logger.info("FHIR connection test successful", connection_id=connection_id)
        else:
            connection.status = 'error'
            logger.error("FHIR connection test failed", connection_id=connection_id)
        
        connection.save()
        
        return {'status': connection.status}
        
    except Exception as e:
        logger.error("FHIR connection test failed", 
                   connection_id=connection_id, 
                   error=str(e))
        raise self.retry(countdown=60, exc=e)


@shared_task(bind=True)
def cleanup_old_fhir_resources(self, days_old: int = 30):
    """Clean up old FHIR resources that are no longer active."""
    try:
        from .models import FhirResource
        
        cutoff_date = timezone.now() - timedelta(days=days_old)
        
        # Mark old inactive resources as inactive
        old_resources = FhirResource.objects.filter(
            is_active=False,
            updated_at__lt=cutoff_date
        )
        
        count = old_resources.count()
        old_resources.delete()
        
        logger.info("Cleaned up old FHIR resources", count=count)
        
        return {'cleaned_count': count}
        
    except Exception as e:
        logger.error("Failed to cleanup old FHIR resources", error=str(e))
        raise
