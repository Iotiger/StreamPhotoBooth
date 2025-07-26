"""
Monitoring views.
"""
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.db import connection
from django.core.cache import cache
from django.utils import timezone
from datetime import datetime, timedelta
import psutil
import os

from apps.fhir_integration.models import SyncOperation, FhirErrorLog, FhirConnection
from apps.patients.models import Patient
from apps.appointments.models import Appointment
from apps.notifications.models import Notification


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def system_metrics(request):
    """Get system performance metrics."""
    try:
        # System metrics
        cpu_percent = psutil.cpu_percent(interval=1)
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage('/')
        
        # Database metrics
        with connection.cursor() as cursor:
            cursor.execute("SELECT COUNT(*) FROM patients_patient")
            patient_count = cursor.fetchone()[0]
            
            cursor.execute("SELECT COUNT(*) FROM appointments_appointment")
            appointment_count = cursor.fetchone()[0]
        
        # Cache metrics
        try:
            cache.get('test_key')
            cache_status = 'connected'
        except Exception:
            cache_status = 'disconnected'
        
        metrics = {
            'system': {
                'cpu_percent': cpu_percent,
                'memory_percent': memory.percent,
                'memory_used_gb': round(memory.used / (1024**3), 2),
                'memory_total_gb': round(memory.total / (1024**3), 2),
                'disk_percent': round((disk.used / disk.total) * 100, 2),
                'disk_used_gb': round(disk.used / (1024**3), 2),
                'disk_total_gb': round(disk.total / (1024**3), 2),
            },
            'database': {
                'patient_count': patient_count,
                'appointment_count': appointment_count,
                'connection_status': 'connected'
            },
            'cache': {
                'status': cache_status
            },
            'timestamp': timezone.now().isoformat()
        }
        
        return Response(metrics)
        
    except Exception as e:
        return Response({
            'error': str(e),
            'timestamp': timezone.now().isoformat()
        }, status=500)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def health_check(request):
    """Comprehensive health check."""
    health_status = {
        'status': 'healthy',
        'timestamp': timezone.now().isoformat(),
        'checks': {}
    }
    
    # Database check
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
        health_status['checks']['database'] = 'healthy'
    except Exception as e:
        health_status['checks']['database'] = f'unhealthy: {str(e)}'
        health_status['status'] = 'unhealthy'
    
    # Cache check
    try:
        cache.set('health_check', 'ok', 10)
        cache.get('health_check')
        health_status['checks']['cache'] = 'healthy'
    except Exception as e:
        health_status['checks']['cache'] = f'unhealthy: {str(e)}'
        health_status['status'] = 'unhealthy'
    
    # FHIR connections check
    try:
        active_connections = FhirConnection.objects.filter(status='active').count()
        total_connections = FhirConnection.objects.count()
        health_status['checks']['fhir_connections'] = f'{active_connections}/{total_connections} active'
    except Exception as e:
        health_status['checks']['fhir_connections'] = f'error: {str(e)}'
    
    return Response(health_status)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def performance_metrics(request):
    """Get performance metrics."""
    try:
        # Get recent sync operations
        recent_syncs = SyncOperation.objects.filter(
            started_at__gte=timezone.now() - timedelta(hours=24)
        )
        
        # Calculate sync performance
        total_syncs = recent_syncs.count()
        successful_syncs = recent_syncs.filter(status='completed').count()
        failed_syncs = recent_syncs.filter(status='failed').count()
        
        # Calculate average sync time
        completed_syncs = recent_syncs.filter(status='completed', completed_at__isnull=False)
        avg_sync_time = None
        if completed_syncs.exists():
            total_time = sum([
                (sync.completed_at - sync.started_at).total_seconds() 
                for sync in completed_syncs
            ])
            avg_sync_time = total_time / completed_syncs.count()
        
        # Recent notifications
        recent_notifications = Notification.objects.filter(
            created_at__gte=timezone.now() - timedelta(hours=24)
        )
        
        notification_stats = {
            'total': recent_notifications.count(),
            'sent': recent_notifications.filter(status='sent').count(),
            'failed': recent_notifications.filter(status='failed').count(),
            'pending': recent_notifications.filter(status='pending').count()
        }
        
        performance = {
            'sync_operations': {
                'total_24h': total_syncs,
                'successful_24h': successful_syncs,
                'failed_24h': failed_syncs,
                'success_rate': (successful_syncs / total_syncs * 100) if total_syncs > 0 else 0,
                'avg_sync_time_seconds': avg_sync_time
            },
            'notifications': notification_stats,
            'timestamp': timezone.now().isoformat()
        }
        
        return Response(performance)
        
    except Exception as e:
        return Response({
            'error': str(e),
            'timestamp': timezone.now().isoformat()
        }, status=500)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def sync_status(request):
    """Get synchronization status."""
    try:
        # Get all FHIR connections
        connections = FhirConnection.objects.all()
        
        sync_status = []
        for connection in connections:
            # Get latest sync operations
            latest_patient_sync = SyncOperation.objects.filter(
                connection=connection,
                operation_type='PATIENT_SYNC'
            ).first()
            
            latest_appointment_sync = SyncOperation.objects.filter(
                connection=connection,
                operation_type='APPOINTMENT_SYNC'
            ).first()
            
            latest_clinical_sync = SyncOperation.objects.filter(
                connection=connection,
                operation_type='CLINICAL_DATA_SYNC'
            ).first()
            
            connection_status = {
                'connection_id': connection.id,
                'facility_name': connection.facility.name,
                'status': connection.status,
                'last_sync_at': connection.last_sync_at.isoformat() if connection.last_sync_at else None,
                'patient_sync': {
                    'status': latest_patient_sync.status if latest_patient_sync else 'never',
                    'last_run': latest_patient_sync.started_at.isoformat() if latest_patient_sync else None
                },
                'appointment_sync': {
                    'status': latest_appointment_sync.status if latest_appointment_sync else 'never',
                    'last_run': latest_appointment_sync.started_at.isoformat() if latest_appointment_sync else None
                },
                'clinical_sync': {
                    'status': latest_clinical_sync.status if latest_clinical_sync else 'never',
                    'last_run': latest_clinical_sync.started_at.isoformat() if latest_clinical_sync else None
                }
            }
            
            sync_status.append(connection_status)
        
        return Response({
            'connections': sync_status,
            'timestamp': timezone.now().isoformat()
        })
        
    except Exception as e:
        return Response({
            'error': str(e),
            'timestamp': timezone.now().isoformat()
        }, status=500)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def error_summary(request):
    """Get error summary."""
    try:
        # Get recent errors
        recent_errors = FhirErrorLog.objects.filter(
            created_at__gte=timezone.now() - timedelta(hours=24)
        )
        
        # Group by severity
        error_summary = {
            'total_errors_24h': recent_errors.count(),
            'by_severity': {
                'critical': recent_errors.filter(severity='critical').count(),
                'high': recent_errors.filter(severity='high').count(),
                'medium': recent_errors.filter(severity='medium').count(),
                'low': recent_errors.filter(severity='low').count(),
            },
            'unresolved_errors': recent_errors.filter(is_resolved=False).count(),
            'recent_errors': []
        }
        
        # Get recent error details
        for error in recent_errors[:10]:
            error_summary['recent_errors'].append({
                'id': error.id,
                'error_code': error.error_code,
                'error_message': error.error_message[:100],
                'severity': error.severity,
                'resource_type': error.resource_type,
                'created_at': error.created_at.isoformat(),
                'is_resolved': error.is_resolved
            })
        
        return Response({
            'error_summary': error_summary,
            'timestamp': timezone.now().isoformat()
        })
        
    except Exception as e:
        return Response({
            'error': str(e),
            'timestamp': timezone.now().isoformat()
        }, status=500)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def active_alerts(request):
    """Get active system alerts."""
    try:
        alerts = []
        
        # Check for failed FHIR connections
        failed_connections = FhirConnection.objects.filter(status='error')
        for connection in failed_connections:
            alerts.append({
                'type': 'fhir_connection_failed',
                'severity': 'high',
                'message': f'FHIR connection to {connection.facility.name} is failing',
                'resource_id': connection.id,
                'created_at': connection.updated_at.isoformat()
            })
        
        # Check for high error rates
        recent_errors = FhirErrorLog.objects.filter(
            created_at__gte=timezone.now() - timedelta(hours=1),
            severity__in=['critical', 'high']
        ).count()
        
        if recent_errors > 10:
            alerts.append({
                'type': 'high_error_rate',
                'severity': 'critical',
                'message': f'{recent_errors} critical/high errors in the last hour',
                'resource_id': None,
                'created_at': timezone.now().isoformat()
            })
        
        # Check for sync failures
        failed_syncs = SyncOperation.objects.filter(
            started_at__gte=timezone.now() - timedelta(hours=6),
            status='failed'
        ).count()
        
        if failed_syncs > 5:
            alerts.append({
                'type': 'sync_failures',
                'severity': 'medium',
                'message': f'{failed_syncs} sync operations failed in the last 6 hours',
                'resource_id': None,
                'created_at': timezone.now().isoformat()
            })
        
        return Response({
            'alerts': alerts,
            'alert_count': len(alerts),
            'timestamp': timezone.now().isoformat()
        })
        
    except Exception as e:
        return Response({
            'error': str(e),
            'timestamp': timezone.now().isoformat()
        }, status=500)













