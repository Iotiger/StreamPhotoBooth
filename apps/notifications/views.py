"""
Notification views.
"""
from rest_framework import generics, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.shortcuts import get_object_or_404

from .models import (
    Notification, NotificationTemplate, NotificationPreference,
    NotificationQueue, NotificationLog
)
from .serializers import (
    NotificationSerializer, NotificationTemplateSerializer,
    NotificationPreferenceSerializer, NotificationQueueSerializer,
    NotificationLogSerializer
)
from .tasks import send_notification_task


class NotificationListCreateView(generics.ListCreateAPIView):
    """List and create notifications."""
    queryset = Notification.objects.all()
    serializer_class = NotificationSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ['patient', 'user', 'channel', 'status', 'priority']
    ordering_fields = ['created_at', 'scheduled_at', 'sent_at']
    ordering = ['-created_at']


class NotificationDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Retrieve, update, or delete a notification."""
    queryset = Notification.objects.all()
    serializer_class = NotificationSerializer
    permission_classes = [IsAuthenticated]


class NotificationTemplateListCreateView(generics.ListCreateAPIView):
    """List and create notification templates."""
    queryset = NotificationTemplate.objects.all()
    serializer_class = NotificationTemplateSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ['template_type', 'channel', 'is_active']


class NotificationTemplateDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Retrieve, update, or delete a notification template."""
    queryset = NotificationTemplate.objects.all()
    serializer_class = NotificationTemplateSerializer
    permission_classes = [IsAuthenticated]


class NotificationPreferenceListCreateView(generics.ListCreateAPIView):
    """List and create notification preferences."""
    queryset = NotificationPreference.objects.all()
    serializer_class = NotificationPreferenceSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ['patient', 'user']


class NotificationPreferenceDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Retrieve, update, or delete notification preferences."""
    queryset = NotificationPreference.objects.all()
    serializer_class = NotificationPreferenceSerializer
    permission_classes = [IsAuthenticated]


class NotificationQueueListView(generics.ListAPIView):
    """List notification queue entries."""
    queryset = NotificationQueue.objects.all()
    serializer_class = NotificationQueueSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ['status', 'priority']
    ordering_fields = ['scheduled_for', 'created_at']
    ordering = ['priority', 'scheduled_for']


class NotificationQueueDetailView(generics.RetrieveAPIView):
    """Retrieve notification queue entry details."""
    queryset = NotificationQueue.objects.all()
    serializer_class = NotificationQueueSerializer
    permission_classes = [IsAuthenticated]


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def send_notification(request):
    """Send a single notification."""
    serializer = NotificationSerializer(data=request.data)
    if serializer.is_valid():
        notification = serializer.save()
        
        # Queue the notification for sending
        task = send_notification_task.delay(notification.id)
        
        return Response({
            'message': 'Notification queued for sending',
            'notification_id': notification.id,
            'task_id': task.id
        }, status=status.HTTP_201_CREATED)
    
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def send_bulk_notifications(request):
    """Send multiple notifications."""
    notifications_data = request.data.get('notifications', [])
    
    if not notifications_data:
        return Response({'error': 'No notifications provided'}, status=status.HTTP_400_BAD_REQUEST)
    
    created_notifications = []
    errors = []
    
    for notification_data in notifications_data:
        serializer = NotificationSerializer(data=notification_data)
        if serializer.is_valid():
            notification = serializer.save()
            created_notifications.append(notification.id)
            
            # Queue the notification for sending
            send_notification_task.delay(notification.id)
        else:
            errors.append({
                'data': notification_data,
                'errors': serializer.errors
            })
    
    return Response({
        'message': f'Created {len(created_notifications)} notifications',
        'created_count': len(created_notifications),
        'error_count': len(errors),
        'errors': errors
    }, status=status.HTTP_201_CREATED)













