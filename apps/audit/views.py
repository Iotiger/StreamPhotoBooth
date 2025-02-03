"""
Audit views.
"""
from rest_framework import generics, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.shortcuts import get_object_or_404
from django.db.models import Count, Q
from django.utils import timezone
from datetime import datetime, timedelta
import csv
from django.http import HttpResponse

from .models import AuditLog
from .serializers import AuditLogSerializer


class AuditLogListView(generics.ListAPIView):
    """List audit logs."""
    queryset = AuditLog.objects.all()
    serializer_class = AuditLogSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ['user', 'action', 'resource_type', 'timestamp']
    search_fields = ['user__username', 'resource_id', 'details']
    ordering_fields = ['timestamp', 'action', 'resource_type']
    ordering = ['-timestamp']


class AuditLogDetailView(generics.RetrieveAPIView):
    """Retrieve audit log details."""
    queryset = AuditLog.objects.all()
    serializer_class = AuditLogSerializer
    permission_classes = [IsAuthenticated]


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def activity_report(request):
    """Generate activity report."""
    # Get date range from query parameters
    start_date = request.query_params.get('start_date')
    end_date = request.query_params.get('end_date')
    
    if not start_date:
        start_date = timezone.now() - timedelta(days=30)
    else:
        start_date = datetime.fromisoformat(start_date)
    
    if not end_date:
        end_date = timezone.now()
    else:
        end_date = datetime.fromisoformat(end_date)
    
    # Get audit logs in date range
    logs = AuditLog.objects.filter(timestamp__range=[start_date, end_date])
    
    # Generate statistics
    stats = {
        'total_activities': logs.count(),
        'unique_users': logs.values('user').distinct().count(),
        'actions': list(logs.values('action').annotate(count=Count('id')).order_by('-count')),
        'resource_types': list(logs.values('resource_type').annotate(count=Count('id')).order_by('-count')),
        'date_range': {
            'start': start_date.isoformat(),
            'end': end_date.isoformat()
        }
    }
    
    return Response(stats)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def compliance_report(request):
    """Generate compliance report for HIPAA auditing."""
    # Get date range from query parameters
    start_date = request.query_params.get('start_date')
    end_date = request.query_params.get('end_date')
    
    if not start_date:
        start_date = timezone.now() - timedelta(days=30)
    else:
        start_date = datetime.fromisoformat(start_date)
    
    if not end_date:
        end_date = timezone.now()
    else:
        end_date = datetime.fromisoformat(end_date)
    
    # Get audit logs in date range
    logs = AuditLog.objects.filter(timestamp__range=[start_date, end_date])
    
    # PHI access logs
    phi_logs = logs.filter(
        resource_type__in=['PATIENT', 'CLINICAL_DATA', 'APPOINTMENT']
    )
    
    # Generate compliance statistics
    compliance_stats = {
        'total_phi_access': phi_logs.count(),
        'unique_phi_users': phi_logs.values('user').distinct().count(),
        'phi_access_by_action': list(phi_logs.values('action').annotate(count=Count('id')).order_by('-count')),
        'phi_access_by_user': list(phi_logs.values('user__username').annotate(count=Count('id')).order_by('-count')[:10]),
        'date_range': {
            'start': start_date.isoformat(),
            'end': end_date.isoformat()
        },
        'compliance_status': 'compliant' if phi_logs.count() > 0 else 'no_phi_access'
    }
    
    return Response(compliance_stats)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def export_audit_logs(request):
    """Export audit logs to CSV."""
    # Get date range from query parameters
    start_date = request.query_params.get('start_date')
    end_date = request.query_params.get('end_date')
    
    if not start_date:
        start_date = timezone.now() - timedelta(days=30)
    else:
        start_date = datetime.fromisoformat(start_date)
    
    if not end_date:
        end_date = timezone.now()
    else:
        end_date = datetime.fromisoformat(end_date)
    
    # Get audit logs in date range
    logs = AuditLog.objects.filter(timestamp__range=[start_date, end_date])
    
    # Create CSV response
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="audit_logs_{start_date.date()}_{end_date.date()}.csv"'
    
    writer = csv.writer(response)
    writer.writerow([
        'ID', 'User', 'Action', 'Resource Type', 'Resource ID', 
        'IP Address', 'User Agent', 'Timestamp', 'Details'
    ])
    
    for log in logs:
        writer.writerow([
            log.id,
            log.user.username if log.user else '',
            log.action,
            log.resource_type,
            log.resource_id or '',
            log.ip_address or '',
            log.user_agent or '',
            log.timestamp.isoformat(),
            str(log.details)
        ])
    
    return response
